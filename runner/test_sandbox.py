"""Try to break out of the run_python sandbox. Run: python runner/test_sandbox.py"""

import json
import pathlib
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from sandbox import Sandbox

LIM = {**json.loads((HERE / "config.json").read_text())["limits"], "sandbox_memory": "2g", "sandbox_cpus": 2}


def isolation():
    with Sandbox(LIM) as s:
        out, _ = s.run_python('''
import os, pathlib, socket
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
''')
        assert "OPEN" not in out and out.count("blocked") == 6, out
        assert "uid 1000" in out and "keys []" in out and "leaked files []" in out, out
        assert "work dir []" in out, out
    return "isolation: no internet, no keys, no answers, read-only system"


def tools_work():
    with Sandbox(LIM) as s:
        out, _ = s.run_python('''
import subprocess, numpy
from amaranth.hdl import *
from amaranth.back import verilog
from amaranth.sim import Simulator
m = Module(); a, b, q = Signal(16), Signal(16), Signal(32)
m.d.sync += q.eq(a * b)
async def tb(ctx):
    ctx.set(a, 6); ctx.set(b, 7); await ctx.tick(); print("sim", ctx.get(q))
sim = Simulator(m); sim.add_clock(1e-6); sim.add_testbench(tb); sim.run()
open("t.v", "w").write(verilog.convert(m, ports=[a, b, q]))
p = subprocess.run(["yosys", "-p", "read_verilog t.v; synth_ecp5 -top top; stat"], capture_output=True, text=True)
print("yosys", p.returncode, "MULT18X18D" in p.stdout, p.stderr[-300:])
''')
        assert "sim 42" in out and "yosys 0 True" in out, out
        kept, _ = s.run_python("import os; print(os.path.exists('/work/t.v'))")
        assert "True" in kept, kept
    with Sandbox(LIM) as s:
        out, _ = s.run_python("import os; print(os.listdir('/work'))")
        assert "[]" in out, out
    return "tools: simulator and yosys work, files last one attempt only"


def limits_hold():
    with Sandbox({**LIM, "seconds_per_tool_call": 4, "tool_calls_per_iteration": 6}) as s:
        out, f = s.run_python("while True: pass")
        assert "second limit" in out and f["seconds"] < 15, out
        out, _ = s.run_python("import subprocess; subprocess.Popen(['sleep','999']); print('ok')")
        assert "ok" in out
        out, _ = s.run_python("import os\nprint([p for p in os.listdir('/proc') if p.isdigit() and b'999' in open(f'/proc/{p}/cmdline','rb').read()])")
        assert "[]" in out, out                              # nothing left running
        out, _ = s.run_python("print('A'*500000 + 'THE-END')")
        assert "cut" in out and "THE-END" in out and len(out) < 21000, len(out)
        out, f = s.run_python("import sys; print('\\u2212 ok'); sys.exit(3)")
        assert f["exit_code"] == 3 and "\u2212 ok" in out, out
        s.run_python("print(1)")
        out, f = s.run_python("print('should not run')")
        assert not f["ran"] and "limit reached" in out, out
        assert not s.run_python(None)[1]["ran"]
    return "limits: time, leftovers, output size and call count all enforced"


def memory_holds():
    with Sandbox({**LIM, "sandbox_memory": "300m"}) as s:
        out, _ = s.run_python("x = []\nwhile True: x.append(bytearray(10**7))")
        assert "exit code: 0" not in out, out
        out, _ = s.run_python("print('still alive')")
        assert "still alive" in out, out
    return "memory: a script that uses too much is stopped, and the sandbox recovers"


with ThreadPoolExecutor() as pool:
    for job in [pool.submit(f) for f in (isolation, tools_work, limits_hold, memory_holds)]:
        print("pass", job.result())
