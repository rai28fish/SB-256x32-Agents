"""The sandbox behind both models' shell tools: one locked-down Docker container
per iteration. No network, no API keys, no repository files, read-only system,
normal user. Files in /work last until the iteration ends.

Each company's tool is run the way its own documentation describes:

  Claude's bash tool   one bash session that stays open between commands, so the
                       working directory and variables carry over; stdout and
                       stderr come back together, as one text.
  GPT's shell tool     every command starts in a fresh bash; stdout, stderr and the
                       exit code come back separately. GPT may ask for a shorter
                       time limit or output length, never a longer one.

The limits are the same for both: tool calls, seconds per call, total tool time,
and characters of output per call. Nothing the model starts keeps running after a
call ends (so the time limit can't be dodged with background jobs), except
Claude's bash session itself. When a command fails, both models are told its
exit code. After every call, both are told how many calls and minutes are left.
"""

import queue
import subprocess
import threading
import time
import uuid

IMAGE = "sb-sandbox"
LIMIT_REACHED = "Tool limit reached for this attempt. The command was not run. You are not able to use tools anymore. Send your final response."


def cut(text, limit, dropped=0):
    """Keep the start and end of long output. dropped: bytes already removed."""
    if len(text) <= limit and not dropped:
        return text
    half = min(limit // 2, len(text) // 2)
    gone = len(text) - 2 * half + dropped
    return text[:half] + f"\n... [{gone:,} characters cut] ...\n" + text[len(text) - half:]


class Sandbox:
    def __init__(self, limits, image=IMAGE):
        self.limits, self.image = limits, image
        self.calls, self.seconds = 0, 0.0 ## time counter to 0 
        self.name = self.session = self.session_pid = None
        self._start()

    # ------------------------------------------------------------- container
    def _docker(self, *args, **kw):
        return subprocess.run(["docker", *args], capture_output=True, **kw)

    def _start(self):
        self.name = f"sb-{uuid.uuid4().hex[:12]}"
        lim = self.limits
        p = self._docker(
            "run", "-d", "--rm", "--name", self.name, ## run in the background, delete when stopped
            "--network", "none", "--read-only", "--user", "1000:1000", ## no wifi, system files read only, not administrator
            "--cap-drop", "ALL", "--security-opt", "no-new-privileges", ## no special powers
            "--pids-limit", "512", "--cpus", str(lim["sandbox_cpus"]), ## caps on processes, CPU, & memory
            "--memory", lim["sandbox_memory"], "--memory-swap", lim["sandbox_memory"],
            "--tmpfs", "/work:rw,exec,size=2g,uid=1000,gid=1000", ##writable file number 1 -- /work
            "--tmpfs", "/tmp:rw,exec,size=1g,mode=1777", self.image) ##other writeable filer -- /tmp
        if p.returncode:
            raise RuntimeError("could not start the sandbox: " + p.stderr.decode(errors="replace"))

    def _alive(self): 
        return self._docker("inspect", "-f", "{{.State.Running}}", self.name).stdout.strip() == b"true"

    def _recover(self):
        """After a crash: a new container. Returns a note for the model, or ''."""
        if self._alive():
            return ""
        self._stop_session()
        self._docker("rm", "-f", self.name)
        self._start()
        return (f"\n[The sandbox crashed (probably out of memory, limit {self.limits['sandbox_memory']}) "
                "and was restarted. Files in /work are gone.]")

    def _kill_all(self, keep=None):
        """Stop every process the model started, except the bash session `keep`."""
        if keep is None:
            self._docker("exec", self.name, "sh", "-c", "kill -9 -1")      # spares PID 1 and itself
        else:
            self._docker("exec", self.name, "sh", "-c",
                         "for d in /proc/[0-9]*; do p=${d#/proc/}; "
                         f'[ "$p" = 1 ] || [ "$p" = $$ ] || [ "$p" = {int(keep)} ] || kill -9 "$p"; '
                         "done 2>/dev/null; true")

    def _put(self, path, text): ## write text into a file inside the container
        self._docker("exec", "-i", self.name, "sh", "-c", f"cat > {path}",
                     input=text.encode("utf-8", errors="replace"))

    def _admit(self):
        """Seconds this call may use, or None once the limits are used up."""
        lim = self.limits
        left = lim["tool_seconds_per_iteration"] - self.seconds
        if self.calls >= lim["tool_calls_per_iteration"] or left < 1:
            return None
        self.calls += 1
        return int(min(lim["seconds_per_tool_call"], left))

    def left(self):
        """The note added to every tool result, e.g. [24 tool calls and 83 minutes left]."""
        calls = self.limits["tool_calls_per_iteration"] - self.calls
        minutes = max(0, int((self.limits["tool_seconds_per_iteration"] - self.seconds) // 60))
        return f"[{calls} tool call{'s' if calls != 1 else ''} and {minutes} minute{'s' if minutes != 1 else ''} left]"

    def image_id(self):
        return self._docker("image", "inspect", "-f", "{{.Id}}", self.image).stdout.decode().strip()

    def close(self): ## delete the container
        self._stop_session()
        if self.name:
            self._docker("rm", "-f", self.name)
            self.name = None

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    # ------------------------------------------------------- Claude: bash tool
    # _start_session opens one bash inside the container and keeps it open. A 
    # background thread (pump) collects its output until the marker indicating completion
    # appears or time runs out. 
    def _stop_session(self):
        if self.session:
            self.session.kill()
            self.session.wait()
            self.session = self.session_pid = None

    def _start_session(self):
        # stderr joins stdout inside the container, so their order is kept
        self.session = subprocess.Popen(
            ["docker", "exec", "-i", "-w", "/work", self.name,
             "bash", "-c", "echo $$; exec bash --norc --noprofile 2>&1"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        self.chunks = queue.Queue()
        stream, chunks = self.session.stdout, self.chunks

        def pump():
            while True:
                data = stream.read1(65536)
                chunks.put(data)
                if not data:
                    return
        threading.Thread(target=pump, daemon=True).start()
        first = b""
        while not first.endswith(b"\n"):
            data = self.chunks.get(timeout=60)
            if not data:
                raise RuntimeError("the bash session did not start")
            first += data
        self.session_pid = int(first)

    def bash(self, tool_input):
        """One call of Anthropic's bash tool. Returns (text, is_error, facts for the log)."""
        if tool_input.get("restart"):
            if self._admit() is None:
                return LIMIT_REACHED, True, {"ran": False}
            self._stop_session()
            self._kill_all()
            return ("Bash session restarted" + self._recover() + "\n" + self.left(),
                    False, {"ran": True, "restart": True})
        command = tool_input.get("command")
        if not isinstance(command, str):
            return "Error: no command given.", True, {"ran": False}
        allowed = self._admit()
        if allowed is None:
            return LIMIT_REACHED, True, {"ran": False}
        if self.session is None or self.session.poll() is not None:
            self._start_session()

        # The command runs from a file with stdin closed, so a program waiting
        # for input cannot swallow the end marker.
        # disown -a: bash forgets background jobs, which are stopped below, so
        # it doesn't print "Killed" notices for them later.
        self._put("/tmp/.command", command + "\n")
        marker = f"__DONE_{uuid.uuid4().hex}__".encode()
        self.session.stdin.write(
            f". /tmp/.command < /dev/null\nprintf '\\n%s %s\\n' {marker.decode()} $?; disown -a\n".encode())
        self.session.stdin.flush()

        keep = self.limits["tool_output_chars"] * 4             # bytes held in memory
        buf, dropped, code, ended = bytearray(), 0, None, False
        t0 = time.monotonic()
        while code is None:
            try:
                data = self.chunks.get(timeout=max(0.0, t0 + allowed - time.monotonic()))
            except queue.Empty:
                break                                           # out of time
            if not data:
                ended = True                                    # the session exited
                break
            buf += data
            recent = bytes(buf[-(len(data) + len(marker) + 30):])
            at = recent.find(marker + b" ")
            if at >= 0 and b"\n" in recent[at + len(marker) + 1:]:
                status = recent[at + len(marker) + 1:].split(b"\n", 1)[0]
                code = int(status) if status.isdigit() else -1
                del buf[len(buf) - len(recent) + at:]
                if buf.endswith(b"\n"):
                    del buf[-1:]                                # the newline before the marker
            elif len(buf) > 3 * keep:
                dropped += len(buf) - 2 * keep - len(marker) - 30
                buf = buf[:keep] + buf[len(buf) - keep - len(marker) - 30:]
        took = time.monotonic() - t0
        self.seconds += took
        text = cut(buf.decode("utf-8", errors="replace"), self.limits["tool_output_chars"], dropped)
        facts = {"ran": True, "exit_code": code, "seconds": round(took, 1)}
        if code is not None:
            self._kill_all(keep=self.session_pid)
            if code:
                text += ("" if text.endswith("\n") or not text else "\n") + f"Exit code {code}"
            text = (text or "(no output)") + self._recover()
            return text + ("" if text.endswith("\n") else "\n") + self.left(), code != 0, facts

        self._stop_session()
        self._kill_all()
        if ended:
            note = "\n[The bash session ended and was restarted. Files in /work are kept.]"
        else:
            note = (f"\nError: command did not finish within {allowed} seconds. "
                    "The bash session was restarted; files in /work are kept.")
            facts["timed_out"] = True
        return (text + note + self._recover()).lstrip("\n") + "\n" + self.left(), True, facts

    # -------------------------------------------------------- GPT: shell tool
    # opens a new shell for each command, all in one call. Same time limit and 
    # parameters as claude, but different structure overall.    
    
    def _read(self, path, limit):
        size = int(self._docker("exec", self.name, "stat", "-c", "%s", path).stdout or 0)
        if size <= limit * 4:
            data = self._docker("exec", self.name, "cat", path).stdout
            return cut(data.decode("utf-8", errors="replace"), limit)
        head = self._docker("exec", self.name, "head", "-c", str(limit * 2), path).stdout
        tail = self._docker("exec", self.name, "tail", "-c", str(limit * 2), path).stdout
        text = head.decode("utf-8", errors="replace") + tail.decode("utf-8", errors="replace")
        return cut(text, limit, size - len(head) - len(tail))

    def shell(self, action):
        """One call of OpenAI's shell tool. Returns (list of outputs, facts for the log)."""
        commands = action.get("commands") or []
        allowed = self._admit() if commands else None
        if allowed is None:
            msg = LIMIT_REACHED if commands else "Error: no commands given."
            return [{"stdout": "", "stderr": msg, "outcome": {"type": "exit", "exit_code": 1}}], {"ran": False}
        requested = action.get("timeout_ms")
        if isinstance(requested, (int, float)) and requested > 0:
            allowed = max(1, min(allowed, int(requested / 1000)))
        chars = self.limits["tool_output_chars"]
        if isinstance(action.get("max_output_length"), int) and action["max_output_length"] > 0:
            chars = min(chars, action["max_output_length"])
        share = max(100, chars // (2 * len(commands)))          # per stream, per command

        t0, results = time.monotonic(), []
        facts = {"ran": True, "commands": len(commands), "outcomes": []}
        for command in commands:
            left = int(t0 + allowed - time.monotonic())
            if left < 1:
                results.append({"stdout": "", "stderr": "Not run: this call's time limit was used up.",
                                "outcome": {"type": "timeout"}})
                facts["outcomes"].append("timeout")
                continue
            f = f"/tmp/.{uuid.uuid4().hex}"
            self._put(f + ".sh", str(command) + "\n")
            run = (f"cd /work && timeout -k 5 {left} bash {f}.sh < /dev/null > {f}.out 2> {f}.err; "
                   "echo $?")
            try:
                status = self._docker("exec", self.name, "sh", "-c", run, timeout=left + 60).stdout.decode().strip()
            except subprocess.TimeoutExpired:
                status = ""
            crashed = self._recover() if not status.isdigit() else ""
            if not crashed:
                self._kill_all()
            out = "" if crashed else self._read(f + ".out", share)
            err = ("" if crashed else self._read(f + ".err", share)) + crashed
            if not crashed:
                self._docker("exec", self.name, "rm", "-f", f + ".sh", f + ".out", f + ".err")
            timed_out = not status.isdigit() or (status in ("124", "137") and
                                                 time.monotonic() - t0 >= allowed - 1)
            outcome = {"type": "timeout"} if timed_out else {"type": "exit", "exit_code": int(status)}
            results.append({"stdout": out, "stderr": err.lstrip("\n"), "outcome": outcome})
            facts["outcomes"].append(outcome.get("exit_code", "timeout"))
        took = time.monotonic() - t0
        self.seconds += took
        facts["seconds"] = round(took, 1)
        last = results[-1]                                      # the note goes after everything
        last["stderr"] += ("" if not last["stderr"] or last["stderr"].endswith("\n") else "\n") + self.left()
        return results, facts
