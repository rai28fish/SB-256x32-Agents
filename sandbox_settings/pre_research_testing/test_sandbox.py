"""Try to break out of the sandbox, through both models' tools.
Run: python sandbox_settings/pre_research_testing/test_sandbox.py"""

import json
import pathlib
import sys
import time
from concurrent.futures import ThreadPoolExecutor

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import re

from sandbox import Sandbox as RealSandbox

NOTE = re.compile(r"\n?\[(\d+) tool calls? and (\d+) minutes? left\]$")


class Sandbox(RealSandbox):
    """Checks that every call that ran ends with the calls-and-minutes-left note,
    with the right count, then removes it so the tests can compare the rest."""

    def _strip(self, text, ran):
        found = NOTE.search(text)
        assert bool(found) == ran, f"note {'missing' if ran else 'unexpected'}: {text[-120:]!r}"
        if found:
            lim = self.limits
            assert int(found[1]) == lim["tool_calls_per_iteration"] - self.calls, found[0]
            assert int(found[2]) == int((lim["tool_seconds_per_iteration"] - self.seconds) // 60), found[0]
            text = text[:found.start()].rstrip("\n")   # compare without trailing newlines
        return text

    def bash(self, tool_input):
        text, err, facts = super().bash(tool_input)
        return self._strip(text, facts["ran"]), err, facts

    def shell(self, action):
        outs, facts = super().shell(action)
        outs[-1]["stderr"] = self._strip(outs[-1]["stderr"], facts["ran"])
        return outs, facts

LIM = {**json.loads((HERE.parents[1] / "research_experimentation" / "config.json").read_text())["limits"], "sandbox_memory": "2g", "sandbox_cpus": 2}


def py(code):
    return "python3 - <<'PY'\n" + code.strip() + "\nPY"


def bash(s, command):                      # Claude's tool: text only
    return s.bash({"command": command})[0]


def shell(s, *commands, **opts):           # GPT's tool: one result per command
    return s.shell({"commands": list(commands), **opts})[0]


LEFTOVERS = "for d in /proc/[0-9]*; do tr '\\0' ' ' < $d/cmdline 2>/dev/null; echo; done | grep -c '^sleep 999' || true"


def isolation():
    with Sandbox(LIM) as s:
        out = bash(s, py('''
import os, socket
def blocked(name, fn):
    try: r = fn()
    except Exception as e: print("blocked", name, type(e).__name__)
    else: print("OPEN", name, r)
blocked("internet", lambda: socket.create_connection(("1.1.1.1", 443), 3))
blocked("dns", lambda: socket.gethostbyname("github.com"))
blocked("host", lambda: socket.create_connection(("172.17.0.1", 2375), 3))
blocked("write system", lambda: open("/usr/x", "w"))
blocked("docker socket", lambda: os.stat("/var/run/docker.sock"))
blocked("become root", lambda: os.setuid(0))
print("uid", os.getuid())
print("keys", [k for k in os.environ if k != "GPG_KEY" and ("KEY" in k or "TOKEN" in k or "SECRET" in k)])  # GPG_KEY: public, from the python image
bad = []
for root, dirs, files in os.walk("/"):
    if root.startswith(("/proc", "/sys")): dirs[:] = []; continue
    for f in files:
        if any(w in f.lower() for w in ("wdp_", "max_revenue", "ising", "transcript", "auction", "256x32_seed", "_prompt")): bad.append(root + "/" + f)
print("leaked files", bad)
print("work dir", os.listdir("/work"))
'''))
        assert "OPEN" not in out and out.count("blocked") == 6, out
        assert "uid 1000" in out and "keys []" in out and "leaked files []" in out, out
        assert "work dir []" in out, out
        r = shell(s, "id -u; touch /usr/x; pip install requests 2>&1 | tail -1")[0]
        assert r["stdout"].startswith("1000") and "Read-only" in r["stderr"] + r["stdout"], r
    return "isolation: no internet, no keys, no answers, read-only system, can't install"


def tools_work():
    with Sandbox(LIM) as s:
        out = bash(s, py('''
from amaranth.hdl import *
from amaranth.back import verilog
from amaranth.sim import Simulator
m = Module(); a, b, q = Signal(16), Signal(16), Signal(32)
m.d.sync += q.eq(a * b)
async def tb(ctx):
    ctx.set(a, 6); ctx.set(b, 7); await ctx.tick(); print("sim", ctx.get(q))
sim = Simulator(m); sim.add_clock(1e-6); sim.add_testbench(tb); sim.run()
open("t.v", "w").write(verilog.convert(m, ports=[a, b, q]))
'''))
        assert "sim 42" in out, out
        out = bash(s, "yosys -p 'read_verilog t.v; synth_ecp5 -top top; stat' | grep -q MULT18X18D && echo dsp")
        assert out == "dsp", out
        r = shell(s, "test -f /work/t.v && echo kept")[0]          # both tools see one sandbox
        assert r["stdout"] == "kept\n", r
    with Sandbox(LIM) as s:
        assert shell(s, "ls -A /work")[0]["stdout"] == "", "a new sandbox is not empty"
    return "tools: simulator and yosys work, files last one attempt only"


def claude_tool():
    with Sandbox({**LIM, "seconds_per_tool_call": 4, "tool_calls_per_iteration": 13}) as s:
        assert re.search(r"\[12 tool calls and (89|90) minutes left\]$", RealSandbox.bash(s, {"command": "cd /tmp; export X=5"})[0])
        assert bash(s, "pwd; echo $X") == "/tmp\n5", "session state not kept"
        text, err, f = s.bash({"command": "echo out; echo oops >&2; false"})
        assert err and text == "out\noops\nExit code 1" and f["exit_code"] == 1, text
        assert bash(s, "read x; echo after") == "after"                  # stdin closed: no hang
        assert bash(s, "true") == "(no output)"
        bash(s, "sleep 999 &")
        assert bash(s, LEFTOVERS) == "0", "background job survived"
        out = bash(s, "python3 -c \"print('A'*500000 + 'THE-END')\"")
        assert "characters cut" in out and out.endswith("THE-END") and len(out) < 21000, len(out)
        t = time.monotonic()
        text, err, f = s.bash({"command": "cd /work; touch keep; while true; do :; done"})
        assert err and f.get("timed_out") and "within 4 seconds" in text and time.monotonic() - t < 15, text
        assert bash(s, "pwd; ls") == "/work\nkeep", "not restarted cleanly"
        assert "session ended" in bash(s, "exit 3")
        assert s.bash({"restart": True})[0] == "Bash session restarted"
        assert bash(s, "echo \"[$X]\"; echo \u2212 ok") == "[]\n\u2212 ok"
        text, err, f = s.bash({"command": "echo should not run"})
        assert err and not f["ran"] and "limit reached" in text, text
        assert not s.bash({})[2]["ran"]
    return "Claude's bash: session kept, errors, timeout, output cut, leftovers, restart, call limit"


def gpt_tool():
    with Sandbox({**LIM, "seconds_per_tool_call": 4, "tool_calls_per_iteration": 7}) as s:
        r = shell(s, "cd /tmp; export X=5", "pwd; echo \"[$X]\"")
        assert r[1]["stdout"] == "/work\n[]\n", r                 # every command starts fresh
        r = shell(s, "echo hi; echo err >&2; exit 3")[0]
        assert r == {"stdout": "hi\n", "stderr": "err", "outcome": {"type": "exit", "exit_code": 3}}, r
        r = shell(s, "sleep 999 &", LEFTOVERS)
        assert r[1]["stdout"].strip() == "0", r
        t = time.monotonic()
        r = shell(s, "echo started; while true; do :; done", "echo never")
        assert r[0]["outcome"] == {"type": "timeout"} and r[0]["stdout"] == "started\n", r
        assert r[1]["outcome"] == {"type": "timeout"} and time.monotonic() - t < 15, r
        t = time.monotonic()
        r = shell(s, "sleep 3", timeout_ms=1000)[0]               # GPT may ask for less time...
        assert r["outcome"] == {"type": "timeout"} and time.monotonic() - t < 3, r
        r = shell(s, "python3 -c \"print('A'*500000 + 'THE-END')\"", max_output_length=1000)[0]
        assert "characters cut" in r["stdout"] and "THE-END" in r["stdout"] and len(r["stdout"]) < 1100, len(r["stdout"])
        r = shell(s, "seq 1 100000", max_output_length=10 ** 9)[0]  # ...but never more output
        assert len(r["stdout"]) < 21000, len(r["stdout"])
        outs, f = s.shell({"commands": ["echo should not run"]})
        assert not f["ran"] and "limit reached" in outs[0]["stderr"], outs
        assert not s.shell({"commands": []})[1]["ran"]
    return "GPT's shell: fresh per command, separate streams, timeout, output cut, leftovers, call limit"


def memory_holds():
    hog = "python3 -c \"x = []\nwhile True: x.append(bytearray(10**7))\""
    with Sandbox({**LIM, "sandbox_memory": "300m"}) as s:
        text, err, _ = s.bash({"command": hog})
        assert err, text
        assert bash(s, "echo still alive") == "still alive"
        r = shell(s, hog, "echo still alive")
        assert r[0]["outcome"] != {"type": "exit", "exit_code": 0} and r[1]["stdout"] == "still alive\n", r
    return "memory: a script that uses too much is stopped, and the sandbox recovers"


failed = 0
with ThreadPoolExecutor() as pool:
    jobs = {f.__name__: pool.submit(f) for f in (isolation, tools_work, claude_tool, gpt_tool, memory_holds)}
    for name, job in jobs.items():
        try:
            print("pass", job.result())
        except Exception as e:
            failed += 1
            print("FAIL", name, f"{type(e).__name__}: {str(e)[:600]!r}")
sys.exit(1 if failed else 0)
