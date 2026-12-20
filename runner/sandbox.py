"""The run_python sandbox: one locked-down Docker container per iteration.

No network, no API keys, no repository files, read-only system, normal user.
"""

import subprocess
import time
import uuid

IMAGE = "sb-sandbox"


class Sandbox:
    def __init__(self, limits, image=IMAGE):
        self.limits, self.image = limits, image
        self.calls, self.seconds = 0, 0.0
        self.name = None
        self._start()

    def _docker(self, *args, **kw):
        return subprocess.run(["docker", *args], capture_output=True, **kw)

    def _start(self):
        self.name = f"sb-{uuid.uuid4().hex[:12]}"
        lim = self.limits
        p = self._docker(
            "run", "-d", "--rm", "--name", self.name,
            "--network", "none", "--read-only", "--user", "1000:1000",
            "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
            "--pids-limit", "512", "--cpus", str(lim["sandbox_cpus"]),
            "--memory", lim["sandbox_memory"], "--memory-swap", lim["sandbox_memory"],
            "--tmpfs", "/work:rw,exec,size=2g,uid=1000,gid=1000",
            "--tmpfs", "/tmp:rw,exec,size=1g,mode=1777", self.image)
        if p.returncode:
            raise RuntimeError("could not start the sandbox: " + p.stderr.decode(errors="replace"))

    def _alive(self):
        p = self._docker("inspect", "-f", "{{.State.Running}}", self.name)
        return p.stdout.strip() == b"true"

    def image_id(self):
        return self._docker("image", "inspect", "-f", "{{.Id}}", self.image).stdout.decode().strip()

    def run_python(self, code):
        """Run one script. Returns (text for the model, facts for the log)."""
        lim = self.limits
        budget = lim["tool_seconds_per_iteration"] - self.seconds
        if self.calls >= lim["tool_calls_per_iteration"] or budget < 1:
            return ("Tool limit reached for this attempt. The script was not run. "
                    "Give your final answer now.", {"ran": False})
        if not isinstance(code, str):
            return "Error: `code` must be a string. The script was not run.", {"ran": False}
        self.calls += 1
        allowed = int(min(lim["seconds_per_tool_call"], budget))
        t0 = time.monotonic()
        # The script's output goes to a file inside the sandbox, so a runaway
        # print loop fills the sandbox's own 1 GB and not this machine.
        cmd = (f"timeout -k 5 {allowed} python - > /tmp/.out 2>&1; code=$?; "
               "kill -9 -1 2>/dev/null; echo $code")
        try:
            p = self._docker("exec", "-i", self.name, "sh", "-c", cmd,
                             input=code.encode("utf-8", errors="replace"), timeout=allowed + 60)
            status = p.stdout.decode().strip()
        except subprocess.TimeoutExpired:
            status = ""
        took = time.monotonic() - t0
        self.seconds += took
        left = lim["tool_calls_per_iteration"] - self.calls

        if not status.isdigit() or not self._alive():
            self._docker("rm", "-f", self.name)
            self._start()
            return (f"The sandbox crashed (probably out of memory, limit {lim['sandbox_memory']}) "
                    f"and was restarted. Files in /work are gone.\n[{left} tool calls left]",
                    {"ran": True, "exit_code": None, "seconds": round(took, 1), "crashed": True})

        code_n, half = int(status), lim["tool_output_chars"] // 2
        # up to 4 bytes per character, so read generously and cut as text
        size = int(self._docker("exec", self.name, "stat", "-c", "%s", "/tmp/.out").stdout or 0)
        keep = lim["tool_output_chars"] * 4
        if size <= keep:
            out = self._docker("exec", self.name, "cat", "/tmp/.out").stdout.decode(errors="replace")
            if len(out) > 2 * half:
                out = out[:half] + f"\n... [{len(out) - 2 * half} characters cut] ...\n" + out[-half:]
        else:
            head = self._docker("exec", self.name, "head", "-c", str(half), "/tmp/.out").stdout
            tail = self._docker("exec", self.name, "tail", "-c", str(half), "/tmp/.out").stdout
            out = (head.decode(errors="replace") + f"\n... [{size - 2 * half} bytes cut] ...\n"
                   + tail.decode(errors="replace"))
        note = f" (stopped after the {allowed} second limit)" if code_n in (124, 137) and took >= allowed else ""
        text = f"exit code: {code_n}{note}\n{out}\n[{took:.1f} s, {left} tool calls left]"
        return text, {"ran": True, "exit_code": code_n, "seconds": round(took, 1)}

    def close(self):
        if self.name:
            self._docker("rm", "-f", self.name)
            self.name = None

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
