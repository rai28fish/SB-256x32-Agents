# OPUS-5.5, seed 28, iteration 3

**Status:** answered · **Tool calls:** 21 of 30 · **Tool time:** 15 of 90 min · **Output tokens:** 129,203 · [Jump to the final answer](#final-answer)

## Message sent to the model

<details>
<summary>Message (48 lines, click to open)</summary>

```text
Implement the feedback below to improve your elaborate function:

*Validation feedback* (minimum standards for the solver):

  elaboration:
    [pass] elaborates to Verilog -- 44421 lines

  simulation:
    [pass] build id reports 256 spins -- got 256
    [pass] busy asserted after start
    [pass] terminated within cycle cap
    [pass] done asserted
    [pass] busy cleared at end
    [pass] cycles counter nonzero -- 2,111

*Synthesis feedback* (yosys):

resource                 used    limit       %
----------------------------------------------
LUT4                   21,083   83,000   25.4%
FF                     20,410   83,000   24.6%
BRAM (DP16KD)             128      208   61.5%
DSP (MULT18X18D)          129      156   82.7%
logic est. (w/ carry)   40,339   83,000   48.6%

*Place and route feedback* (nextpnr-ecp5):

  Build succeeded.

    yosys             5m09.4s   ok
    nextpnr-ecp5     13m47.4s   ok
    ecppack           0m01.6s   ok
    whole build      19m27.6s

*FPGA feedback*:

accepted 22 bids
revenue: 11554 / 12803 = 90.2%
feasible: True
cycles on chip: 1285868
time: 25.717ms (50 MHz clock cycle)
wall: 87.8 ms (includes network round-trip)
energy (debugging value): -887450


All rules and requirements from the first message still apply, including the
output format. You have a new, empty sandbox with the same shell/bash tool and
the same limits. This concludes the feedback for attempt 2 of 5.
```

</details>

### Tool call 1

```bash
mkdir -p /work && cd /work && cat > stat2.py << 'EOF'
import numpy as np
def make_inst(seed, n=256, items=32, nb=(1,4), pen=0.25):
    rng = np.random.default_rng(seed)
    bundles = [rng.choice(items, size=rng.integers(*nb), replace=False) for _ in range(n)]
    v = np.array([rng.uniform(0.5, 1.5) * len(b) for b in bundles]); v = v / v.max() * 0.5
    conf = np.zeros((n, n), bool)
    for i in range(n):
        for j in range(i + 1, n):
            if len(set(bundles[i]) & set(bundles[j])) > 0: conf[i, j] = conf[j, i] = True
    J = np.where(conf, -2208/16384, 0.0)
    h = v / 2 - 0.1348 * conf.sum(1) * pen
    return J, h
def dsb(J,h,n_steps,dt,c0,delta,seed):
    rng=np.random.default_rng(seed); n=len(h)
    x=rng.uniform(-.1,.1,n); y=rng.uniform(-.1,.1,n); a=0; ast=delta/n_steps
    s_old=np.sign(x); flips=[]
    for t in range(n_steps):
        f=J@np.sign(x)+h
        y=y+(-(delta-a)*x+c0*f)*dt
        x=x+delta*y*dt
        w=np.abs(x)>1; x[w]=np.sign(x[w]); y[w]=0
        a+=ast
        s=np.sign(x); flips.append((s!=s_old).sum()); s_old=s
    return np.array(flips)
n=256
for pen in [0.25, 1.0]:
  J,h=make_inst(1, pen=pen)
  for dt in [0.1, 0.5, 1.0, 1.25]:
    for c0 in [0.1, 0.5, 2.0]:
        F=dsb(J,h,1000,dt,c0,1.0,0)
        prev=np.concatenate([[0],F[:-1]])
        pred=np.where(2*prev>n, n-F, F).sum()
        exact=np.minimum(F,n-F).sum()
        hyb=0
        for p,f in zip(prev,F):
            if p<n/4: hyb+=f
            elif p>3*n/4: hyb+=n-f
            else: hyb+=min(f,n-f)+5
        print(f"pen={pen} dt={dt} c0={c0}: meanF={F.mean():6.1f} pred={pred/1000:6.1f} exact={exact/1000:6.1f} hyb={hyb/1000:6.1f}")
EOF
timeout 600 python3 stat2.py
```

<details>
<summary>Output (25 lines, click to open)</summary>

```text
pen=0.25 dt=0.1 c0=0.1: meanF=   7.3 pred=   7.3 exact=   7.3 hyb=   7.3
pen=0.25 dt=0.1 c0=0.5: meanF=   6.5 pred=   6.5 exact=   6.5 hyb=   6.5
pen=0.25 dt=0.1 c0=2.0: meanF=   5.9 pred=   5.9 exact=   5.9 hyb=   5.9
pen=0.25 dt=0.5 c0=0.1: meanF=  33.4 pred=  33.4 exact=  33.4 hyb=  33.6
pen=0.25 dt=0.5 c0=0.5: meanF=  34.4 pred=  34.5 exact=  34.4 hyb=  34.6
pen=0.25 dt=0.5 c0=2.0: meanF=  44.5 pred=  44.2 exact=  44.1 hyb=  44.9
pen=0.25 dt=1.0 c0=0.1: meanF=  64.8 pred=  65.5 exact=  63.0 hyb=  66.6
pen=0.25 dt=1.0 c0=0.5: meanF= 143.6 pred=  61.0 exact=  60.9 hyb=  63.0
pen=0.25 dt=1.0 c0=2.0: meanF= 255.2 pred=   0.8 exact=   0.8 hyb=   0.8
pen=0.25 dt=1.25 c0=0.1: meanF=  76.4 pred=  76.6 exact=  74.7 hyb=  78.3
pen=0.25 dt=1.25 c0=0.5: meanF= 242.8 pred=  13.2 exact=  13.2 hyb=  13.2
pen=0.25 dt=1.25 c0=2.0: meanF= 255.9 pred=   0.1 exact=   0.1 hyb=   0.2
pen=1.0 dt=0.1 c0=0.1: meanF=   4.9 pred=   4.9 exact=   4.9 hyb=   4.9
pen=1.0 dt=0.1 c0=0.5: meanF=   3.6 pred=   3.6 exact=   3.6 hyb=   3.6
pen=1.0 dt=0.1 c0=2.0: meanF=   1.9 pred=   1.9 exact=   1.9 hyb=   1.9
pen=1.0 dt=0.5 c0=0.1: meanF=  24.3 pred=  24.3 exact=  24.3 hyb=  24.7
pen=1.0 dt=0.5 c0=0.5: meanF=  16.5 pred=  16.8 exact=  16.5 hyb=  16.6
pen=1.0 dt=0.5 c0=2.0: meanF=  55.7 pred=  64.7 exact=  13.1 hyb=  58.0
pen=1.0 dt=1.0 c0=0.1: meanF=  47.3 pred=  52.6 exact=  45.6 hyb=  47.2
pen=1.0 dt=1.0 c0=0.5: meanF= 108.1 pred= 111.1 exact=  22.0 hyb= 108.9
pen=1.0 dt=1.0 c0=2.0: meanF=  98.4 pred=  77.1 exact=  61.0 hyb=  63.3
pen=1.0 dt=1.25 c0=0.1: meanF=  62.2 pred=  67.3 exact=  60.2 hyb=  63.3
pen=1.0 dt=1.25 c0=0.5: meanF= 166.5 pred=  70.6 exact=  13.1 hyb=  68.2
pen=1.0 dt=1.25 c0=2.0: meanF= 150.0 pred=  22.9 exact=  22.9 hyb=  23.7
[29 tool calls and 89 minutes left]
```

</details>

### Tool call 2

```bash
cd /work && cat >> stat2.py << 'EOF'
print("----- policies (avg picks/step) + defer overhead 5")
for pen in [0.25, 1.0]:
  J,h=make_inst(1, pen=pen)
  for dt in [0.5, 1.0, 1.25]:
    for c0 in [0.1, 0.5, 2.0]:
        F=dsb(J,h,1000,dt,c0,1.0,0)
        p1=np.concatenate([[0],F[:-1]]); p2=np.concatenate([[0,0],F[:-2]])
        pred1=np.where(2*p1>n, n-F, F).mean()
        pred2=np.where(2*p2>n, n-F, F).mean()
        exact=np.minimum(F,n-F).mean()
        # defer only if uncertain: p1,p2 disagree or near middle
        c=[]
        for a,b,f in zip(p1,p2,F):
            sa, sb = 2*a>n, 2*b>n
            if a < 48 and b < 48: c.append(f)
            elif sa==sb and abs(2*a-n)>64 and abs(2*b-n)>64 and False: c.append(n-f if sa else f)
            else: c.append(min(f,n-f)+5)
        print(f"pen={pen} dt={dt} c0={c0}: meanF={F.mean():6.1f} pred1={pred1:6.1f} pred2={pred2:6.1f} exact={exact:6.1f} deferU={np.mean(c):6.1f}")
EOF
timeout 600 python3 stat2.py 2>&1 | sed -n '/policies/,$p'
```

<details>
<summary>Output (20 lines, click to open)</summary>

```text
----- policies (avg picks/step) + defer overhead 5
pen=0.25 dt=0.5 c0=0.1: meanF=  33.4 pred1=  33.4 pred2=  33.4 exact=  33.4 deferU=  34.8
pen=0.25 dt=0.5 c0=0.5: meanF=  34.4 pred1=  34.5 pred2=  34.6 exact=  34.4 deferU=  36.0
pen=0.25 dt=0.5 c0=2.0: meanF=  44.5 pred1=  44.2 pred2=  44.5 exact=  44.1 deferU=  46.8
pen=0.25 dt=1.0 c0=0.1: meanF=  64.8 pred1=  65.5 pred2=  64.5 exact=  63.0 deferU=  66.9
pen=0.25 dt=1.0 c0=0.5: meanF= 143.6 pred1=  61.0 pred2=  61.5 exact=  60.9 deferU=  65.4
pen=0.25 dt=1.0 c0=2.0: meanF= 255.2 pred1=   0.8 pred2=   1.0 exact=   0.8 deferU=   5.8
pen=0.25 dt=1.25 c0=0.1: meanF=  76.4 pred1=  76.6 pred2=  76.3 exact=  74.7 deferU=  79.2
pen=0.25 dt=1.25 c0=0.5: meanF= 242.8 pred1=  13.2 pred2=  13.5 exact=  13.2 deferU=  18.2
pen=0.25 dt=1.25 c0=2.0: meanF= 255.9 pred1=   0.1 pred2=   0.4 exact=   0.1 deferU=   5.1
pen=1.0 dt=0.5 c0=0.1: meanF=  24.3 pred1=  24.3 pred2=  24.3 exact=  24.3 deferU=  25.3
pen=1.0 dt=0.5 c0=0.5: meanF=  16.5 pred1=  16.8 pred2=  16.8 exact=  16.5 deferU=  16.7
pen=1.0 dt=0.5 c0=2.0: meanF=  55.7 pred1=  64.7 pred2= 116.2 exact=  13.1 deferU=  36.3
pen=1.0 dt=1.0 c0=0.1: meanF=  47.3 pred1=  52.6 pred2=  54.0 exact=  45.6 deferU=  48.8
pen=1.0 dt=1.0 c0=0.5: meanF= 108.1 pred1= 111.1 pred2= 111.6 exact=  22.0 deferU=  25.6
pen=1.0 dt=1.0 c0=2.0: meanF=  98.4 pred1=  77.1 pred2=  66.3 exact=  61.0 deferU=  65.4
pen=1.0 dt=1.25 c0=0.1: meanF=  62.2 pred1=  67.3 pred2=  68.2 exact=  60.2 deferU=  64.1
pen=1.0 dt=1.25 c0=0.5: meanF= 166.5 pred1=  70.6 pred2=  70.6 exact=  13.1 deferU=  17.4
pen=1.0 dt=1.25 c0=2.0: meanF= 150.0 pred1=  22.9 pred2=  23.1 exact=  22.9 deferU=  26.3
[28 tool calls and 89 minutes left]
```

</details>

### Tool call 3

```bash
mkdir -p /work && cd /work && ls; cat > note.txt << 'EOF'
v2 = submitted attempt 2 (routable, 90.2%, 1285868 cycles)
EOF
ls
```

Output:

```text
stat2.py
note.txt
stat2.py
[27 tool calls and 89 minutes left]
```

### Tool call 4

```bash
cd /work && cat > header.py << 'EOF'
import os
from amaranth.hdl import Cat, Elaboratable, Module, Mux, Signal, signed
from amaranth.lib.memory import Memory

N_SPINS = int(os.environ.get("NSP", "256"))  # one spin per bid
FXP_W = 16
C0_FRAC = 12
FXP_FRAC = 14
PUMP_FRAC = 30
J_COUNT = N_SPINS * N_SPINS
H_COUNT = N_SPINS
CTRL, N_SPINS_REG, N_STEPS, N_RESTARTS = 0, 1, 2, 3
DT, C0, DELTA, A_STEP, SEED = 4, 5, 6, 7, 8
LOAD, PUSH = 9, 10
CYCLES, ENERGY, SPINS_0, SPINS_1, SPINS_2, SPINS_3, SPINS_4, SPINS_5, SPINS_6, SPINS_7, ID = 11, 12, 16, 17, 18, 19, 20, 21, 22, 23, 15

class SBCore(Elaboratable):
    def __init__(self):
        self.start      = Signal()
        self.n_spins    = Signal(range(N_SPINS + 1))
        self.n_steps    = Signal(16)
        self.n_restarts = Signal(8)
        self.seed       = Signal(32)
        self.dt     = Signal(signed(FXP_W))
        self.c0     = Signal(signed(FXP_W))
        self.delta  = Signal(signed(FXP_W))
        self.a_step = Signal(signed(32))
        self.ld_target = Signal()
        self.ld_index  = Signal(17)
        self.ld_data   = Signal(signed(FXP_W))
        self.ld_en     = Signal()
        self.done        = Signal()
        self.busy        = Signal()
        self.spins       = Signal(N_SPINS)
        self.best_energy = Signal(signed(32))
        self.cycles      = Signal(32)

EOF
cat > model.py << 'EOF'
import numpy as np
def wrap(v, w):
    v &= (1 << w) - 1
    return v - (1 << w) if v >> (w - 1) else v
def sat(v, w):
    lo = -(1 << (w - 1)); hi = (1 << (w - 1)) - 1
    return max(lo, min(hi, v))
def xs(v):
    v ^= (v << 13) & 0xFFFFFFFF; v ^= v >> 17; v ^= (v << 5) & 0xFFFFFFFF; return v
def small(v12):
    w = wrap(v12, 12); return w - (w >> 2) + (w >> 4) - (w >> 6)
def model(J, h, n, n_steps, n_restarts, seed, dt, c0, delta, a_step, N, stats=None):
    XF = 24; ONE = 1 << XF; UW = 28; FW = 26
    K1 = wrap(delta * dt, 32); K = wrap(K1 * dt, 48)
    M2 = sat(K * c0 >> 25, 35); m10 = wrap(K * delta, 64); dm = wrap(K * a_step, 80)
    K1_18 = wrap(K1 >> 14, 18)
    prng = seed if seed else 0x2545F491
    best = None; bsp = None
    J = np.array(J, dtype=np.int64); h = np.array(h, dtype=np.int64)
    flips_tot = 0; fl = []
    for r in range(max(1, n_restarts)):
        m1acc = m10 << 16
        F = h.copy()
        x = [0] * N; u = [0] * N
        for j in range(n):
            x0 = small(prng & 0xFFF); y0 = small((prng >> 16) & 0xFFF)
            prng = xs(prng)
            x[j] = x0 << 10
            u[j] = wrap((K1_18 * y0) >> 4, UW)
            F += J[j] * (-1 if x0 < 0 else 1)
        for t in range(n_steps):
            M1 = sat(m1acc >> 43, 35)
            nx = list(x); nu = list(u)
            for i in range(n):
                F18 = sat(int(F[i]) >> 3, 18)
                xq = x[i] >> 8
                d = ((M2 * F18) >> 16) - ((M1 * xq) >> 21)
                un = wrap(u[i] + d, 40); xn = wrap(x[i] + u[i] + d, 40)
                if xn > ONE: nx[i] = ONE; nu[i] = 0
                elif xn < -ONE: nx[i] = -ONE; nu[i] = 0
                else: nx[i] = xn; nu[i] = wrap(un, UW)
            c = 0
            for i in range(n):
                if (nx[i] < 0) != (x[i] < 0):
                    c += 1
                    F += 2 * J[i] * (-1 if nx[i] < 0 else 1)
            flips_tot += c; fl.append(c)
            x, u = nx, nu
            m1acc -= dm
        E2 = 0
        for i in range(n):
            s = -1 if x[i] < 0 else 1
            E2 += s * int(F[i] + h[i])
        E = -(E2 >> 1)
        sp = sum((1 << i) for i in range(n) if x[i] >= 0)
        if best is None or E < best: best, bsp = E, sp
    if stats is not None: stats['flips'] = flips_tot; stats['fl'] = fl
    return best, bsp
def energy(J, h, sp, n):
    s = np.array([1 if (sp >> i) & 1 else -1 for i in range(n)])
    Jm = np.array(J)[:n, :n].astype(np.int64); hv = np.array(h[:n]).astype(np.int64)
    return int(-(s @ Jm @ s) // 2 - hv @ s)
def make_inst(seed, n, items, nb=(1, 3), pen=0.25):
    rng = np.random.default_rng(seed)
    bundles = [rng.choice(items, size=rng.integers(*nb), replace=False) for _ in range(n)]
    v = np.array([rng.uniform(0.5, 1.5) * len(b) for b in bundles]); v = v / v.max() * 0.5
    conf = np.zeros((n, n), bool)
    for i in range(n):
        for j in range(i + 1, n):
            if len(set(bundles[i]) & set(bundles[j])) > 0: conf[i, j] = conf[j, i] = True
    J = np.where(conf, -2208, 0).astype(int)
    deg = conf.sum(1)
    hf = v / 2 - 0.1348 * deg * pen
    h = np.clip(np.round(hf * 16384), -32000, 32000).astype(int)
    return J, h, conf, v
EOF
cat > tb.py << 'EOF'
import os, sys, time
import numpy as np
import sbcore
from amaranth.lib.memory import Memory as _M
MEMS = []
class RecMem(_M):
    def __init__(self, *a, **k):
        super().__init__(*a, **k); MEMS.append(self)
sbcore.Memory = RecMem
from model import *
from amaranth.sim import Simulator
N = sbcore.N_SPINS
BACK = int(os.environ.get("BACK", "0"))
n = int(os.environ.get("NACT", N)); steps = int(os.environ.get("STEPS", 30)); rest = int(os.environ.get("REST", 2))
J, h, conf, v = make_inst(int(os.environ.get("INST", 3)), N, int(os.environ.get("ITEMS", 16)), nb=(1, int(os.environ.get("NB", 3))), pen=float(os.environ.get("PEN", 0.25)))
dt, c0, delta = int(os.environ.get("DT", 8192)), int(os.environ.get("C0", 2048)), 16384
a_step = (1 << 30) // max(1, steps)
seed = int(os.environ.get("SEED", 12345))
dut = sbcore.SBCore()
res = {}
P = 32 if N >= 32 else N; NCH = N // P
async def tb(ctx):
    if BACK:
        jms = [mm for mm in MEMS if mm.shape.width == NCH * 16 and mm.depth == 2 * N]
        hms = [mm for mm in MEMS if mm.shape.width == 16 and mm.depth == NCH]
        assert len(jms) == P and len(hms) == P, (len(jms), len(hms))
        for l in range(P):
            for r in range(N):
                val = 0
                for c in range(NCH): val |= (int(J[r, l * NCH + c]) & 0xFFFF) << (16 * c)
                ctx.set(jms[l].data[r], val)
            for c in range(NCH): ctx.set(hms[l].data[c], int(h[l * NCH + c]) & 0xFFFF)
    else:
        ctx.set(dut.ld_target, 0)
        for idx in range(N * N):
            ctx.set(dut.ld_index, idx); ctx.set(dut.ld_data, int(J.flat[idx])); ctx.set(dut.ld_en, 1)
            await ctx.tick()
        ctx.set(dut.ld_target, 1)
        for idx in range(N + 3):
            ctx.set(dut.ld_index, idx); ctx.set(dut.ld_data, int(h[idx]) if idx < N else 999); ctx.set(dut.ld_en, 1)
            await ctx.tick()
        ctx.set(dut.ld_en, 0)
        await ctx.tick(); await ctx.tick()
    for s, val in [(dut.n_spins, n), (dut.n_steps, steps), (dut.n_restarts, rest), (dut.seed, seed),
                   (dut.dt, dt), (dut.c0, c0), (dut.delta, delta), (dut.a_step, a_step)]:
        ctx.set(s, val)
    ctx.set(dut.start, 1); await ctx.tick(); ctx.set(dut.start, 0)
    for c in range(400000):
        await ctx.tick()
        if ctx.get(dut.done): break
    res['cycles'] = ctx.get(dut.cycles); res['E'] = ctx.get(dut.best_energy); res['sp'] = ctx.get(dut.spins)
sim = Simulator(dut); sim.add_clock(1e-8); sim.add_testbench(tb)
t0 = time.time(); sim.run(); wall = time.time() - t0
st = {}
Em, spm = model(J.tolist(), h.tolist(), n, steps, rest, seed, dt, c0, delta, a_step, N, st)
ok = res['E'] == Em and res['sp'] == spm and energy(J.tolist(), h.tolist(), res['sp'], n) == Em
fl = np.array(st['fl']); exact = np.minimum(fl, n - fl).sum()
print(f"N={N} n={n} steps={steps} rest={rest} dt={dt} c0={c0} pen={os.environ.get('PEN',0.25)}: HW E={res['E']} cyc={res['cycles']} | MOD E={Em} flips={st['flips']} sum_min={exact} | match={ok} wall={wall:.1f}s")
EOF
cat > gen.py << 'EOF'
import sbcore
from amaranth.back import rtlil
d=sbcore.SBCore()
t=rtlil.convert(d, name="top", ports=[d.start,d.n_spins,d.n_steps,d.n_restarts,d.seed,d.dt,d.c0,d.delta,d.a_step,d.ld_target,d.ld_index,d.ld_data,d.ld_en,d.done,d.busy,d.spins,d.best_energy,d.cycles])
open("top.il","w").write(t)
EOF
echo ok
```

Output:

```text
ok
[26 tool calls and 89 minutes left]
```

### Tool call 5

```bash
cd /work && cat > elab.py << 'EOF'
    def elaborate(self, platform):
        m = Module()
        from amaranth.hdl import Const, unsigned, Array

        N = N_SPINS
        P = 32 if N >= 32 else N          # lanes; lane l owns spins l*NCH .. l*NCH+NCH-1
        NCH = N // P                      # spins per lane = chunks per sweep
        KB = max(1, (NCH - 1).bit_length())
        LB = max(1, (P - 1).bit_length())
        JB = max(1, (N - 1).bit_length())
        W = FXP_W
        LW = NCH * W                      # per-lane J word (NCH columns)
        DEPTH = 2 * N                     # rows 0..N-1 = J, last row stays zero
        AB = (DEPTH - 1).bit_length()
        ZROW = DEPTH - 1
        FW = 25                           # coupling-sum accumulator, Q10.14
        XF = 24                           # x / u fractional bits
        XW = XF + 3
        UW = XF + 4
        MW = 35                           # M1/M2 Q6.29
        ONE = 1 << XF
        NG = 4 if P >= 4 else 1           # replicated scalar groups
        GL = P // NG

        def sat(v, width):
            vw = len(v)
            if vw <= width:
                return v
            hi = v[width - 1:]
            ok = (hi == 0) | (hi == (1 << (vw - width + 1)) - 1)
            return Mux(ok, v[0:width],
                       Mux(v[-1], Const(1 << (width - 1), width), Const((1 << (width - 1)) - 1, width)))

        def tree_sum(vals):
            vals = list(vals)
            while len(vals) > 1:
                nv = [vals[a] + vals[a + 1] for a in range(0, len(vals) - 1, 2)]
                if len(vals) % 2:
                    nv.append(vals[-1])
                vals = nv
            return vals[0]

        # ------------------------------------------------------------------ load port (registered)
        ld_en = Signal(); ld_idx = Signal(17); ld_dat = Signal(W); ld_tgt = Signal()
        m.d.sync += [ld_en.eq(self.ld_en), ld_idx.eq(self.ld_index), ld_dat.eq(self.ld_data),
                     ld_tgt.eq(self.ld_target)]
        col = ld_idx[0:JB]
        row = ld_idx[JB:2 * JB]
        slot = col[0:KB]
        lane = col[KB:JB]
        jwe = Signal(); hwe = Signal()
        m.d.comb += [jwe.eq(ld_en & ~ld_tgt & (ld_idx < J_COUNT)),
                     hwe.eq(ld_en & ld_tgt & (ld_idx < H_COUNT))]
        oh = Signal(NCH)
        m.d.comb += oh.eq(Const(1, NCH) << slot)

        # ------------------------------------------------------------------ pick / row-read pipeline
        pk_v = Signal(); pk_j = Signal(JB); pk_m = Signal(); pk_1x = Signal()
        sig = Signal()                    # global sign of stored coupling sums
        pa_v = Signal(); pa_j = Signal(AB, init=ZROW); pa_m = Signal(); pa_1x = Signal()
        f1_v = Signal()
        f1_mc = [Signal(init=q, name=f"f1_m{q}") for q in range(2)]
        f1_xc = [Signal(init=q, name=f"f1_1x{q}") for q in range(2)]
        m.d.sync += [pa_v.eq(pk_v), pa_j.eq(Mux(pk_v, pk_j, ZROW)), pa_m.eq((pk_m ^ sig) & pk_v),
                     pa_1x.eq(pk_1x), f1_v.eq(pa_v)]
        m.d.sync += [x.eq(pa_m) for x in f1_mc] + [x.eq(pa_1x) for x in f1_xc]
        f_clear = Signal()
        f_clr_c = [Signal(init=q, name=f"f_clr{q}") for q in range(2)]
        m.d.sync += [x.eq(f_clear) for x in f_clr_c]

        # ------------------------------------------------------------------ control / shared regs
        actv = Signal(N)
        Cn = Signal(range(NCH + 1))
        n_eff = Signal(range(N + 1))
        m.d.comb += n_eff.eq(Mux(self.n_spins > N, N, self.n_spins))

        iss_v = Signal(); iss_e = Signal()
        kreg = Signal(KB)
        kg = [Signal(KB, init=(g + 1) % (1 << KB), name=f"kg{g}") for g in range(NG)]
        s0_v = Signal(); s0_k = Signal(KB); s0_e = Signal()
        s1_v = Signal(); s1_k = Signal(KB); s1_e = Signal()
        s2_v = Signal(); s2_k = Signal(KB); s2_e = Signal()
        m.d.sync += [s0_v.eq(iss_v), s0_k.eq(kreg), s0_e.eq(iss_e),
                     s1_v.eq(s0_v), s1_k.eq(s0_k), s1_e.eq(s0_e),
                     s2_v.eq(s1_v), s2_k.eq(s1_k), s2_e.eq(s1_e)]
        M1g = [Signal(signed(MW), init=g + 1, name=f"M1g{g}") for g in range(NG)]
        M2g = [Signal(signed(MW), init=g + 1, name=f"M2g{g}") for g in range(NG)]

        iw_v = Signal(); iw_j = Signal(JB); iw_x = Signal(signed(XW)); iw_y = Signal(signed(16))
        K1_18 = Signal(signed(18))
        iw_u = Signal(signed(UW))
        m.d.comb += iw_u.eq((K1_18 * iw_y) >> 4)

        mBv = Signal(P); push_sgn = Signal(P); flipv = Signal(P)
        sp_cur = Signal(N)
        eclr = Signal(); eshift = Signal()
        eacc = [Signal(signed(29), name=f"eacc{l}") for l in range(P)]

        for l in range(P):
            g = l // GL
            hq = (2 * l) // P
            f1_m = f1_mc[hq]; f1_1x = f1_xc[hq]; f_clear_r = f_clr_c[hq]
            kl = kg[g]
            # J columns l*NCH.. of every row, plus h slice and x/u state
            jm = Memory(shape=unsigned(LW), depth=DEPTH, init=[])
            m.submodules[f"jm{l}"] = jm
            jw = jm.write_port(granularity=W)
            jr = jm.read_port()
            m.d.comb += [jw.addr.eq(row), jw.data.eq(ld_dat.replicate(NCH)),
                         jw.en.eq(Mux(jwe & (lane == l), oh, 0)), jr.addr.eq(pa_j)]
            hm = Memory(shape=unsigned(W), depth=NCH, init=[])
            m.submodules[f"hm{l}"] = hm
            hw = hm.write_port()
            hr = hm.read_port(domain="comb")
            m.d.comb += [hw.addr.eq(slot), hw.data.eq(ld_dat), hw.en.eq(hwe & (lane == l)),
                         hr.addr.eq(kl)]
            lm = Memory(shape=unsigned(XW + UW), depth=NCH, init=[])
            m.submodules[f"lm{l}"] = lm
            lr = lm.read_port(domain="comb")
            lw = lm.write_port()
            m.d.comb += lr.addr.eq(kl)

            # coupling-sum accumulators (local to this lane)
            Gl = []
            for c in range(NCH):
                Gi = Signal(signed(FW), name=f"G{l}_{c}", reset_less=True)
                jv = jr.data[c * W:(c + 1) * W].as_signed()
                op = Signal(signed(FW), name=f"op{l}_{c}")
                m.d.comb += op.eq(Mux(f1_1x, jv, jv << 1))
                opx = Signal(FW, name=f"opx{l}_{c}")
                m.d.comb += opx.eq(op.as_unsigned() ^ f1_m.replicate(FW))
                ssum = Cat(Const(1, 1), Gi.as_unsigned()) + Cat(f1_m, opx)
                with m.If(f_clear_r):
                    m.d.sync += Gi.eq(0)
                with m.Else():
                    m.d.sync += Gi.eq(ssum[1:FW + 1])
                Gl.append(Gi)

            # S0 : select spin, F = h + sig*G
            gsel = Signal(signed(FW), name=f"gsel{l}")
            m.d.comb += gsel.eq(Array(Gl)[kl])
            hx = Signal(signed(FW), name=f"hx{l}")
            m.d.comb += hx.eq(hr.data.as_signed())
            gx = Signal(FW, name=f"gx{l}")
            m.d.comb += gx.eq(gsel.as_unsigned() ^ sig.replicate(FW))
            fsum = Signal(signed(FW), name=f"fsum{l}")
            m.d.comb += fsum.eq((Cat(Const(1, 1), hx.as_unsigned()) + Cat(sig, gx))[1:FW + 1])
            asel = Array([actv[l * NCH + k] for k in range(NCH)])[kl]
            s0_F = Signal(signed(FW), name=f"s0_F{l}", reset_less=True)
            s0_F18 = Signal(signed(18), name=f"s0_F18_{l}", reset_less=True)
            s0_h = Signal(signed(W), name=f"s0_h{l}", reset_less=True)
            s0_x = Signal(signed(XW), name=f"s0_x{l}", reset_less=True)
            s0_u = Signal(signed(UW), name=f"s0_u{l}", reset_less=True)
            s0_a = Signal(name=f"s0_a{l}", reset_less=True)
            m.d.sync += [s0_F.eq(fsum), s0_F18.eq(sat(fsum >> 3, 18)), s0_h.eq(hr.data),
                         s0_x.eq(lr.data[0:XW]), s0_u.eq(lr.data[XW:XW + UW]), s0_a.eq(asel)]
            for k in range(NCH):
                with m.If(s0_v & s0_e & (s0_k == k)):
                    m.d.sync += sp_cur[l * NCH + k].eq(~s0_x[-1] & s0_a)

            # energy accumulator (local), reduced by a neighbour chain
            ev = Signal(signed(29), name=f"ev{l}")
            m.d.comb += ev.eq(s0_F + s0_h)
            eneg = s0_x[-1]
            evx = Signal(29, name=f"evx{l}")
            m.d.comb += evx.eq(ev.as_unsigned() ^ eneg.replicate(29))
            esum = (Cat(Const(1, 1), eacc[l].as_unsigned()) + Cat(eneg, evx))[1:30]
            with m.If(eclr):
                m.d.sync += eacc[l].eq(0)
            with m.Elif(eshift):
                m.d.sync += eacc[l].eq(eacc[l + 1] if l + 1 < P else 0)
            with m.Elif(s0_v & s0_e & s0_a):
                m.d.sync += eacc[l].eq(esum)

            # S1 : multipliers
            s1_p1 = Signal(signed(MW + 18), name=f"s1_p1_{l}", reset_less=True)
            s1_p2 = Signal(signed(MW + 18), name=f"s1_p2_{l}", reset_less=True)
            s1_xu = Signal(signed(XW + 2), name=f"s1_xu{l}", reset_less=True)
            s1_u = Signal(signed(UW), name=f"s1_u{l}", reset_less=True)
            s1_xs = Signal(name=f"s1_xs{l}", reset_less=True)
            s1_a = Signal(name=f"s1_a{l}", reset_less=True)
            xq = s0_x[XF - 16:XF + 2].as_signed()
            m.d.sync += [s1_p1.eq(M1g[g] * xq), s1_p2.eq(M2g[g] * s0_F18),
                         s1_xu.eq(s0_x + s0_u), s1_u.eq(s0_u), s1_xs.eq(s0_x[-1]), s1_a.eq(s0_a)]
            # S2 : momentum / position
            d = (s1_p2 >> 16) - (s1_p1 >> 21)
            s2_un = Signal(signed(40), name=f"s2_un{l}", reset_less=True)
            s2_xn = Signal(signed(40), name=f"s2_xn{l}", reset_less=True)
            s2_xs = Signal(name=f"s2_xs{l}", reset_less=True)
            s2_a = Signal(name=f"s2_a{l}", reset_less=True)
            m.d.sync += [s2_un.eq(s1_u + d), s2_xn.eq(s1_xu + d), s2_xs.eq(s1_xs), s2_a.eq(s1_a)]
            # S3 : wall, write-back, flip detect
            top = s2_xn[XF:40]
            neg = s2_xn[39]
            lo = Signal(name=f"lo{l}"); hi = Signal(name=f"hi{l}")
            m.d.comb += [lo.eq(neg & ~(top == (1 << (40 - XF)) - 1)),
                         hi.eq(~neg & ~((top == 0) | ((top == 1) & (s2_xn[0:XF] == 0))))]
            x_out = Signal(signed(XW), name=f"x_out{l}")
            u_out = Signal(signed(UW), name=f"u_out{l}")
            m.d.comb += [x_out.eq(Mux(hi, ONE, Mux(lo, -ONE, s2_xn))),
                         u_out.eq(Mux(hi | lo, 0, s2_un))]
            chg = neg ^ s2_xs
            m.d.comb += [flipv[l].eq(s2_a & chg), mBv[l].eq(s2_a & ~chg), push_sgn[l].eq(neg)]
            with m.If(iw_v & (iw_j[KB:JB] == l)):
                m.d.comb += [lw.addr.eq(iw_j[0:KB]), lw.data.eq(Cat(iw_x, iw_u)), lw.en.eq(1)]
            with m.Else():
                m.d.comb += [lw.addr.eq(s2_k), lw.data.eq(Cat(x_out, u_out)),
                             lw.en.eq(s2_v & ~s2_e & s2_a)]

        # ------------------------------------------------------------------ flip counting / mode history
        imm = Signal(init=1)              # mode chosen at step start (no deferral)
        neg_f = Signal()                  # process unflipped spins after a global sign flip
        decided = Signal(init=1)
        flipr = Signal(P, reset_less=True)
        fpv = Signal(); fpl = Signal()
        m.d.sync += [flipr.eq(flipv), fpv.eq(s2_v & ~s2_e), fpl.eq(s2_v & ~s2_e & (s2_k == Cn - 1))]
        pc = Signal(range(P + 1))
        m.d.comb += pc.eq(tree_sum([flipr[i] for i in range(P)]))
        fc = Signal(range(N + 1)); fc1 = Signal(range(N + 1)); fc2 = Signal(range(N + 1))
        ftot = Signal(range(2 * N + 1))
        m.d.comb += ftot.eq(fc + pc)
        fc_clr = Signal()
        with m.If(fc_clr):
            m.d.sync += [fc.eq(0), fc1.eq(0), fc2.eq(0)]
        with m.Elif(fpv & fpl):
            m.d.sync += [fc.eq(0), fc1.eq(ftot), fc2.eq(fc1)]
        with m.Elif(fpv):
            m.d.sync += fc.eq(ftot)

        # ------------------------------------------------------------------ flip table (per chunk)
        tA = Array([Signal(P, name=f"tA{k}") for k in range(NCH)])
        tB = Array([Signal(P, name=f"tB{k}") for k in range(NCH)])
        tS = Array([Signal(P, name=f"tS{k}") for k in range(NCH)])
        tv = Signal(NCH); nzA = Signal(NCH); nzB = Signal(NCH)
        cur_v = Signal(); cur_k = Signal(KB); cur_mask = Signal(P); cur_sgn = Signal(P)
        wr_v = Signal()
        m.d.comb += wr_v.eq(s2_v & ~s2_e)
        effp = Signal(P)
        m.d.comb += effp.eq(Mux(neg_f, mBv, flipv))
        pend = Signal(NCH)
        m.d.comb += pend.eq(tv & Mux(neg_f, nzB, nzA) & decided.replicate(NCH))
        plow = Signal(NCH)
        m.d.comb += plow.eq(pend & (~pend + 1))
        pidx = Signal(KB)
        for t in range(KB):
            m.d.comb += pidx[t].eq(Cat(*([plow[k] for k in range(NCH) if (k >> t) & 1] + [Const(0, 1)])).any())
        any_pend = Signal()
        m.d.comb += any_pend.eq(pend != 0)

        low = Signal(P)
        m.d.comb += low.eq(cur_mask & (~cur_mask + 1))
        bidx = Signal(LB)
        for t in range(LB):
            m.d.comb += bidx[t].eq(Cat(*[low[i] for i in range(P) if (i >> t) & 1]).any())
        rest = Signal(P)
        m.d.comb += rest.eq(cur_mask & ~low)
        pick_en = Signal()
        do_pick = Signal()
        m.d.comb += do_pick.eq(cur_v & pick_en)
        need_load = Signal()
        m.d.comb += need_load.eq(~cur_v | (do_pick & (rest == 0)))
        load_tab = Signal(); bypass = Signal()
        m.d.comb += [load_tab.eq(need_load & any_pend),
                     bypass.eq(need_load & ~any_pend & wr_v & decided & imm & (effp != 0))]
        with m.If(need_load):
            with m.If(any_pend):
                m.d.sync += [cur_v.eq(1), cur_k.eq(pidx),
                             cur_mask.eq(Mux(neg_f, tB[pidx], tA[pidx])), cur_sgn.eq(tS[pidx])]
            with m.Elif(bypass):
                m.d.sync += [cur_v.eq(1), cur_k.eq(s2_k), cur_mask.eq(effp), cur_sgn.eq(push_sgn)]
            with m.Else():
                m.d.sync += cur_v.eq(0)
        with m.Elif(do_pick):
            m.d.sync += cur_mask.eq(rest)
        with m.If(wr_v):
            m.d.sync += [tA[s2_k].eq(flipv), tB[s2_k].eq(mBv), tS[s2_k].eq(push_sgn)]
        for k in range(NCH):
            with m.If(wr_v & (s2_k == k)):
                m.d.sync += [nzA[k].eq(flipv != 0), nzB[k].eq(mBv != 0), tv[k].eq(~bypass)]
            with m.Elif(load_tab & (pidx == k)):
                m.d.sync += tv[k].eq(0)

        fsm_pk_v = Signal(); fsm_pk_j = Signal(JB); fsm_pk_m = Signal()
        m.d.comb += [
            pk_v.eq(fsm_pk_v | do_pick),
            pk_j.eq(Mux(do_pick, Cat(cur_k, bidx), fsm_pk_j)),
            pk_m.eq(Mux(do_pick, cur_sgn.bit_select(bidx, 1), fsm_pk_m)),
            pk_1x.eq(~do_pick),
        ]

        # ------------------------------------------------------------------ scalar setup (serial multiplier)
        mul_a = Signal(signed(48)); mul_b = Signal(32); mul_acc = Signal(signed(80))
        mul_cnt = Signal(5); mul_idx = Signal(3)
        K1 = Signal(signed(32)); K = Signal(signed(48)); m10 = Signal(signed(64)); dm = Signal(signed(80))
        m1acc = Signal(signed(96))
        M1_next = Signal(signed(MW)); M1_0 = Signal(signed(MW))
        m.d.sync += [M1_next.eq(sat((m1acc - dm) >> 43, MW)), M1_0.eq(sat(m1acc >> 43, MW))]
        addend = Mux(mul_b[31], Mux(mul_cnt == 0, -mul_a, mul_a), 0)

        # PRNG
        prng = Signal(32)
        r1 = prng ^ (prng << 13)[0:32]
        r2 = r1 ^ (r1 >> 17)
        r3 = r2 ^ (r2 << 5)[0:32]
        def small(v12):
            w = v12.as_signed()
            return w - (w >> 2) + (w >> 4) - (w >> 6)
        x0 = Signal(signed(16)); y0 = Signal(signed(16))
        m.d.comb += [x0.eq(small(prng[0:12])), y0.eq(small(prng[16:28]))]

        # ------------------------------------------------------------------ FSM
        (S_IDLE, S_SETUP, S_MUL, S_MULST, S_ICLR, S_ISP, S_IWAIT, S_STEP,
         S_FE, S_FEW, S_FSUM, S_FCMP) = range(12)
        state = Signal(4)
        cnt = Signal(range(P + 2))
        jcnt = Signal(range(N + 1))
        iss_cnt = Signal(range(NCH + 1))
        sc = Signal(16)
        rs = Signal(8)
        first = Signal()
        E2 = Signal(signed(40))
        bestE = Signal(signed(40))
        best_sp = Signal(N)
        busy = Signal(); done = Signal(); cyc = Signal(32)
        m.d.comb += [self.busy.eq(busy), self.done.eq(done), self.cycles.eq(cyc),
                     self.spins.eq(best_sp), self.best_energy.eq(bestE[0:32])]
        with m.If(busy):
            m.d.sync += cyc.eq(cyc + 1)

        m.d.sync += iw_v.eq(0)
        step_done = Signal()
        last = Signal()
        early = Signal()
        m.d.comb += [
            early.eq(wr_v & (s2_k == Cn - 1) & imm & decided & (effp == 0) & (Cn > 1)),
            step_done.eq((iss_cnt == Cn) & ~s0_v & ~s1_v & (~s2_v | early) & ~any_pend & ~cur_v
                         & ~pa_v & ~f1_v & decided),
            last.eq((sc + 1) >= self.n_steps),
        ]
        neg_ok = (Cn == NCH) if NCH >= 4 else Const(0, 1)
        lo1 = (fc1 << 2) < n_eff
        lo2 = (fc2 << 2) < n_eff
        hi1 = (fc1 << 2) > (n_eff + (n_eff << 1))
        hi2 = (fc2 << 2) > (n_eff + (n_eff << 1))

        with m.Switch(state):
            with m.Case(S_SETUP):
                with m.Switch(mul_idx):
                    with m.Case(0):
                        m.d.sync += [mul_a.eq(self.delta), mul_b.eq(self.dt)]
                    with m.Case(1):
                        m.d.sync += [mul_a.eq(K1), mul_b.eq(self.dt)]
                    with m.Case(2):
                        m.d.sync += [mul_a.eq(K), mul_b.eq(self.c0)]
                    with m.Case(3):
                        m.d.sync += [mul_a.eq(K), mul_b.eq(self.delta)]
                    with m.Default():
                        m.d.sync += [mul_a.eq(K), mul_b.eq(self.a_step)]
                m.d.sync += [mul_acc.eq(0), mul_cnt.eq(0), state.eq(S_MUL)]
            with m.Case(S_MUL):
                m.d.sync += [mul_acc.eq((mul_acc << 1) + addend), mul_b.eq(mul_b << 1),
                             mul_cnt.eq(mul_cnt + 1)]
                with m.If(mul_cnt == 31):
                    m.d.sync += state.eq(S_MULST)
            with m.Case(S_MULST):
                with m.Switch(mul_idx):
                    with m.Case(0):
                        m.d.sync += [K1.eq(mul_acc[0:32]), K1_18.eq(mul_acc[14:32])]
                    with m.Case(1):
                        m.d.sync += K.eq(mul_acc[0:48])
                    with m.Case(2):
                        m.d.sync += [x.eq(sat(mul_acc >> 25, MW)) for x in M2g]
                    with m.Case(3):
                        m.d.sync += m10.eq(mul_acc[0:64])
                    with m.Default():
                        m.d.sync += dm.eq(mul_acc)
                m.d.sync += mul_idx.eq(mul_idx + 1)
                with m.If(mul_idx == 4):
                    m.d.sync += state.eq(S_ICLR)
                with m.Else():
                    m.d.sync += state.eq(S_SETUP)
            with m.Case(S_ICLR):
                m.d.comb += [f_clear.eq(1), eclr.eq(1)]
                m.d.sync += [m1acc.eq(m10 << 16), jcnt.eq(0), cnt.eq(0), sig.eq(0)]
                with m.If(n_eff == 0):
                    m.d.sync += state.eq(S_IWAIT)
                with m.Else():
                    m.d.sync += state.eq(S_ISP)
            with m.Case(S_ISP):
                m.d.comb += [fsm_pk_v.eq(1), fsm_pk_j.eq(jcnt), fsm_pk_m.eq(x0[-1])]
                m.d.sync += [prng.eq(r3), iw_v.eq(1), iw_j.eq(jcnt), iw_x.eq(x0 << (XF - 14)),
                             iw_y.eq(y0), jcnt.eq(jcnt + 1)]
                with m.If(jcnt == n_eff - 1):
                    m.d.sync += [state.eq(S_IWAIT), cnt.eq(0)]
            with m.Case(S_IWAIT):
                m.d.comb += fc_clr.eq(1)
                m.d.sync += [cnt.eq(cnt + 1), imm.eq(1), neg_f.eq(0), decided.eq(1)]
                with m.If(cnt == 1):
                    m.d.sync += [iss_cnt.eq(0), sc.eq(0)]
                    m.d.sync += [x.eq(M1_0) for x in M1g]
                    with m.If(self.n_steps == 0):
                        m.d.sync += state.eq(S_FE)
                    with m.Else():
                        m.d.sync += state.eq(S_STEP)
            with m.Case(S_STEP):
                m.d.comb += [
                    pick_en.eq(Mux(imm, Mux(neg_f, iss_cnt == Cn, (iss_cnt + 3) >= Cn), decided)),
                    iss_v.eq((iss_cnt < Cn) | (step_done & ~last & (Cn != 0))),
                ]
                with m.If(iss_cnt == 2):
                    with m.If(~neg_ok | (lo1 & lo2)):
                        m.d.sync += [imm.eq(1), neg_f.eq(0), decided.eq(1)]
                    with m.Elif(hi1 & hi2):
                        m.d.sync += [imm.eq(1), neg_f.eq(1), decided.eq(1)]
                    with m.Else():
                        m.d.sync += [imm.eq(0), neg_f.eq(0), decided.eq(0)]
                with m.If(imm & neg_f & iss_v & (iss_cnt == Cn - 1)):
                    m.d.sync += sig.eq(~sig)
                with m.If(~imm & ~decided & fpv & fpl):
                    m.d.sync += decided.eq(1)
                    with m.If((ftot << 1) > n_eff):
                        m.d.sync += [neg_f.eq(1), sig.eq(~sig)]
                with m.If(step_done):
                    m.d.sync += [iss_cnt.eq(1), sc.eq(sc + 1), m1acc.eq(m1acc - dm)]
                    m.d.sync += [x.eq(M1_next) for x in M1g]
                    with m.If(last):
                        m.d.sync += [state.eq(S_FE), iss_cnt.eq(0)]
                with m.Elif(iss_cnt < Cn):
                    m.d.sync += iss_cnt.eq(iss_cnt + 1)
            with m.Case(S_FE):
                m.d.comb += [iss_v.eq(1), iss_e.eq(1)]
                m.d.sync += [iss_cnt.eq(iss_cnt + 1), E2.eq(0)]
                with m.If(iss_cnt == Cn - 1):
                    m.d.sync += [state.eq(S_FEW), cnt.eq(0)]
            with m.Case(S_FEW):
                m.d.sync += cnt.eq(cnt + 1)
                with m.If(cnt == 2):
                    m.d.sync += [state.eq(S_FSUM), cnt.eq(0)]
            with m.Case(S_FSUM):
                m.d.comb += eshift.eq(1)
                m.d.sync += [E2.eq(E2 + eacc[0]), cnt.eq(cnt + 1)]
                with m.If(cnt == P - 1):
                    m.d.sync += state.eq(S_FCMP)
            with m.Case(S_FCMP):
                Ecur = -(E2 >> 1)
                with m.If(first | (Ecur < bestE)):
                    m.d.sync += [bestE.eq(Ecur), best_sp.eq(sp_cur), first.eq(0)]
                m.d.sync += rs.eq(rs + 1)
                with m.If((rs + 1) >= Mux(self.n_restarts == 0, 1, self.n_restarts)):
                    m.d.sync += [state.eq(S_IDLE), busy.eq(0), done.eq(1)]
                with m.Else():
                    m.d.sync += state.eq(S_ICLR)

        with m.If(iss_v):
            m.d.sync += [x.eq(Mux(x == Cn - 1, 0, x + 1)) for x in [kreg] + kg]
        with m.If(step_done):
            m.d.sync += tv.eq(0)

        with m.If(self.start):
            m.d.sync += [
                kreg.eq(0), sig.eq(0), tv.eq(0),
                *[x.eq(0) for x in kg],
                state.eq(S_SETUP), mul_idx.eq(0), busy.eq(1), done.eq(0), cyc.eq(0),
                prng.eq(Mux(self.seed == 0, 0x2545F491, self.seed)),
                actv.eq(Cat(*[n_eff > i for i in range(N)])),
                Cn.eq(Mux(n_eff >= NCH, NCH, n_eff)),
                rs.eq(0), first.eq(1), bestE.eq(0), best_sp.eq(0), cur_v.eq(0),
            ]
        return m
EOF
cat header.py elab.py > sbcore.py
(NSP=64 NACT=64 STEPS=40 REST=2 timeout 800 python3 tb.py > t64a.log 2>&1 &)
(NSP=256 BACK=1 STEPS=40 REST=2 DT=20480 C0=8192 timeout 800 python3 tb.py > t256a.log 2>&1 &)
(NSP=256 BACK=1 STEPS=40 REST=1 DT=16384 C0=2048 PEN=1.0 ITEMS=32 NB=4 timeout 800 python3 tb.py > t256b.log 2>&1 &)
NSP=256 BACK=1 STEPS=60 REST=2 DT=1638 C0=2048 ITEMS=32 timeout 800 python3 tb.py; sleep 20; cat t64a.log t256a.log t256b.log
```

Output:

```text
N=256 n=256 steps=60 rest=2 dt=1638 c0=2048 pen=0.25: HW E=-603499 cyc=2377 | MOD E=-603499 flips=448 sum_min=448 | match=True wall=22.8s
N=64 n=64 steps=40 rest=2 dt=8192 c0=2048 pen=0.25: HW E=-89897 cyc=1380 | MOD E=-89897 flips=515 sum_min=515 | match=True wall=22.9s
N=256 n=256 steps=40 rest=2 dt=20480 c0=8192 pen=0.25: HW E=13769127 cyc=1923 | MOD E=13769127 flips=20121 sum_min=323 | match=True wall=18.7s
N=256 n=256 steps=40 rest=1 dt=16384 c0=2048 pen=1.0: HW E=-3566289 cyc=3425 | MOD E=-3566289 flips=3346 sum_min=2510 | match=True wall=26.4s
[25 tool calls and 89 minutes left]
```

### Tool call 6

```bash
cd /work && (NSP=64 NACT=45 STEPS=50 REST=3 C0=8192 timeout 800 python3 tb.py > r1.log 2>&1 &) ; (NSP=256 BACK=1 NACT=200 STEPS=40 REST=2 DT=16384 C0=2048 PEN=1.0 NB=4 ITEMS=32 timeout 800 python3 tb.py > r2.log 2>&1 &); (NSP=256 BACK=1 STEPS=0 REST=2 timeout 800 python3 tb.py > r3.log 2>&1 &); NSP=256 BACK=1 STEPS=30 REST=3 DT=20480 C0=2048 PEN=1.0 NB=4 ITEMS=32 SEED=0 timeout 800 python3 tb.py; sleep 30; cat r1.log r2.log r3.log
```

Output:

```text
N=256 n=256 steps=30 rest=3 dt=20480 c0=2048 pen=1.0: HW E=3703791 cyc=6679 | MOD E=3703791 flips=18520 sum_min=4506 | match=True wall=35.3s
N=64 n=45 steps=50 rest=3 dt=8192 c0=8192 pen=0.25: HW E=-84781 cyc=1939 | MOD E=-84781 flips=619 sum_min=619 | match=True wall=26.0s
N=256 n=200 steps=40 rest=2 dt=16384 c0=2048 pen=1.0: HW E=-3180249 cyc=4078 | MOD E=-3180249 flips=2715 sum_min=2663 | match=True wall=32.9s
N=256 n=256 steps=0 rest=2 dt=8192 c0=2048 pen=0.25: HW E=-469955 cyc=776 | MOD E=-469955 flips=0 sum_min=0.0 | match=True wall=6.7s
[24 tool calls and 88 minutes left]
```

### Tool call 7

```bash
cd /work && python3 gen.py && time (timeout 840 yosys -q -p "read_rtlil top.il; synth_ecp5 -top top; tee -o stat.txt stat" > yosys.log 2>&1); grep -E "DP16KD|MULT18|LUT4|TRELLIS_FF|CCU2C|DPR16|PFUMX|L6MUX|cells" stat.txt | head -20; tail -3 yosys.log
```

Output:

```text

real	0m55.819s
user	1m1.947s
sys	0m1.104s
    52309 cells
     8555   CCU2C
      128   DP16KD
       41   L6MUX21
    21273   LUT4
      129   MULT18X18D
     1095   PFUMX
      576   TRELLIS_DPR16X4
    20512   TRELLIS_FF
[23 tool calls and 87 minutes left]
```

### Tool call 8

```bash
cd /work && cp elab.py elab_v3a.py && python3 - << 'EOF'
s = open("elab.py").read()
def rep(a, b, cnt=1):
    global s
    assert s.count(a) == cnt, (a, s.count(a))
    s = s.replace(a, b)
rep("""        s2_v = Signal(); s2_k = Signal(KB); s2_e = Signal()
        m.d.sync += [s0_v.eq(iss_v), s0_k.eq(kreg), s0_e.eq(iss_e),
                     s1_v.eq(s0_v), s1_k.eq(s0_k), s1_e.eq(s0_e),
                     s2_v.eq(s1_v), s2_k.eq(s1_k), s2_e.eq(s1_e)]""",
"""        s2_v = Signal(); s2_k = Signal(KB); s2_e = Signal()
        iss_last = Signal(); s0_l = Signal(); s1_l = Signal(); s2_l = Signal()
        m.d.sync += [s0_v.eq(iss_v), s0_k.eq(kreg), s0_e.eq(iss_e),
                     s1_v.eq(s0_v), s1_k.eq(s0_k), s1_e.eq(s0_e),
                     s2_v.eq(s1_v), s2_k.eq(s1_k), s2_e.eq(s1_e),
                     s0_l.eq(iss_v & iss_last), s1_l.eq(s0_l), s2_l.eq(s1_l)]
        Cmask = Signal(NCH)
        isd = Signal(NCH)
        mv = Signal(NCH, init=(1 << NCH) - 1)
        unst = Signal(P)""")
rep("""            m.d.comb += [flipv[l].eq(s2_a & chg), mBv[l].eq(s2_a & ~chg), push_sgn[l].eq(neg)]""",
"""            m.d.comb += [flipv[l].eq(s2_a & chg), mBv[l].eq(s2_a & ~chg), push_sgn[l].eq(neg),
                         unst[l].eq(s2_a & ~(hi | lo))]""")
rep("""fpl.eq(s2_v & ~s2_e & (s2_k == Cn - 1))]""", """fpl.eq(s2_v & ~s2_e & s2_l)]""")
rep("""            early.eq(wr_v & (s2_k == Cn - 1) & imm & decided & (effp == 0) & (Cn > 1)),""",
    """            early.eq(wr_v & s2_l & imm & decided & (effp == 0) & (Cn > 1)),""")
# issue order selection
rep("""        with m.If(iss_v):
            m.d.sync += [x.eq(Mux(x == Cn - 1, 0, x + 1)) for x in [kreg] + kg]
        with m.If(step_done):
            m.d.sync += tv.eq(0)
""", """        def lowest(v, nb):
            lo_ = v & (~v + 1)
            r = Signal(nb)
            for t in range(nb):
                m.d.comb += r[t].eq(Cat(*([lo_[k] for k in range(len(v)) if (k >> t) & 1] + [Const(0, 1)])).any())
            return r
        cur_oh = Signal(NCH)
        m.d.comb += cur_oh.eq(Const(1, NCH) << kreg)
        isd_after = Signal(NCH)
        m.d.comb += isd_after.eq(Mux(step_done, cur_oh, isd | Mux(iss_v, cur_oh, 0)))
        avail = Signal(NCH)
        m.d.comb += avail.eq(Cmask & ~isd_after)
        nsrc = Signal(NCH)
        m.d.comb += nsrc.eq(Mux(Cn > 1, Cmask & ~cur_oh, Cmask))
        src = Signal(NCH)
        m.d.comb += src.eq(Mux(avail != 0, Mux((avail & mv) != 0, avail & mv, avail),
                               Mux((nsrc & mv) != 0, nsrc & mv, nsrc)))
        knext = lowest(src, KB)
        m.d.comb += iss_last.eq(avail == 0)
        with m.If(iss_v):
            m.d.sync += [x.eq(knext) for x in [kreg] + kg]
            m.d.sync += isd.eq(isd_after)
        with m.If(wr_v):
            m.d.sync += mv.bit_select(s2_k, 1).eq(unst != 0)
        with m.If(step_done):
            m.d.sync += tv.eq(0)
""")
rep("""                m.d.sync += [m1acc.eq(m10 << 16), jcnt.eq(0), cnt.eq(0), sig.eq(0)]""",
    """                m.d.sync += [m1acc.eq(m10 << 16), jcnt.eq(0), cnt.eq(0), sig.eq(0), mv.eq((1 << NCH) - 1)]""")
rep("""                with m.If(cnt == 1):
                    m.d.sync += [iss_cnt.eq(0), sc.eq(0)]""", """                with m.If(cnt == 1):
                    m.d.sync += [iss_cnt.eq(0), sc.eq(0), isd.eq(0), kreg.eq(0)]
                    m.d.sync += [x.eq(0) for x in kg]""")
rep("""                    with m.If(last):
                        m.d.sync += [state.eq(S_FE), iss_cnt.eq(0)]""", """                    with m.If(last):
                        m.d.sync += [state.eq(S_FE), iss_cnt.eq(0), isd.eq(0)]""")
rep("""                kreg.eq(0), sig.eq(0), tv.eq(0),""", """                kreg.eq(0), sig.eq(0), tv.eq(0), isd.eq(0),
                Cmask.eq(Cat(*[n_eff > k for k in range(NCH)])),""")
open("elab.py", "w").write(s)
EOF
cat header.py elab.py > sbcore.py
(NSP=64 NACT=64 STEPS=40 REST=2 timeout 800 python3 tb.py > t64a.log 2>&1 &)
(NSP=256 BACK=1 STEPS=40 REST=2 DT=20480 C0=8192 timeout 800 python3 tb.py > t256a.log 2>&1 &)
(NSP=256 BACK=1 STEPS=40 REST=1 DT=16384 C0=2048 PEN=1.0 ITEMS=32 NB=4 timeout 800 python3 tb.py > t256b.log 2>&1 &)
NSP=256 BACK=1 STEPS=60 REST=2 DT=1638 C0=2048 ITEMS=32 timeout 800 python3 tb.py; sleep 15; cat t64a.log t256a.log t256b.log
```

Output:

```text
N=256 n=256 steps=60 rest=2 dt=1638 c0=2048 pen=0.25: HW E=-603499 cyc=2377 | MOD E=-603499 flips=448 sum_min=448 | match=True wall=24.6s
N=64 n=64 steps=40 rest=2 dt=8192 c0=2048 pen=0.25: HW E=-89897 cyc=1380 | MOD E=-89897 flips=515 sum_min=515 | match=True wall=23.6s
N=256 n=256 steps=40 rest=2 dt=20480 c0=8192 pen=0.25: HW E=13769127 cyc=1923 | MOD E=13769127 flips=20121 sum_min=323 | match=True wall=20.2s
N=256 n=256 steps=40 rest=1 dt=16384 c0=2048 pen=1.0: HW E=-3566289 cyc=3425 | MOD E=-3566289 flips=3346 sum_min=2510 | match=True wall=27.8s
[22 tool calls and 86 minutes left]
```

### Tool call 9

```bash
cd /work && cat header.py elab_v3a.py > sbcore_a.py && sed -i 's/^import sbcore$/import sbcore_a as sbcore/' tb.py && sed -n 3p tb.py && cp tb.py tb_a.py && sed -i 's/^import sbcore_a as sbcore$/import sbcore/' tb.py && (NSP=256 BACK=1 STEPS=400 REST=1 DT=1638 C0=2048 ITEMS=32 timeout 800 python3 tb_a.py > ra1.log 2>&1 &); (NSP=256 BACK=1 STEPS=400 REST=1 DT=1638 C0=8192 PEN=1.0 NB=4 ITEMS=32 timeout 800 python3 tb_a.py > ra2.log 2>&1 &); (NSP=256 BACK=1 STEPS=400 REST=1 DT=1638 C0=8192 PEN=1.0 NB=4 ITEMS=32 timeout 800 python3 tb.py > rb2.log 2>&1 &); NSP=256 BACK=1 STEPS=400 REST=1 DT=1638 C0=2048 ITEMS=32 timeout 800 python3 tb.py; sleep 10; echo A; cat ra1.log ra2.log; echo B; cat rb2.log
```

Output:

```text
import sbcore_a as sbcore
N=256 n=256 steps=400 rest=1 dt=1638 c0=2048 pen=0.25: HW E=-285261 cyc=6458 | MOD E=-285261 flips=2694 sum_min=2694 | match=True wall=67.8s
A
N=256 n=256 steps=400 rest=1 dt=1638 c0=2048 pen=0.25: HW E=-285261 cyc=6458 | MOD E=-285261 flips=2694 sum_min=2694 | match=True wall=61.4s
N=256 n=256 steps=400 rest=1 dt=1638 c0=8192 pen=1.0: HW E=-3888785 cyc=4841 | MOD E=-3888785 flips=436 sum_min=436 | match=True wall=51.0s
B
N=256 n=256 steps=400 rest=1 dt=1638 c0=8192 pen=1.0: HW E=-3888785 cyc=4841 | MOD E=-3888785 flips=436 sum_min=436 | match=True wall=59.0s
[21 tool calls and 84 minutes left]
```

### Tool call 10

```bash
cd /work && cp elab_v3a.py elab.py && python3 - << 'EOF'
s = open("elab.py").read()
def rep(a, b, cnt=1):
    global s
    assert s.count(a) == cnt, (a[:60], s.count(a))
    s = s.replace(a, b)
rep("""        f_clear = Signal()
        f_clr_c = [Signal(init=q, name=f"f_clr{q}") for q in range(2)]
        m.d.sync += [x.eq(f_clear) for x in f_clr_c]""",
"""        f_clear = Signal()
        f_clr_c = [Signal(init=q, name=f"f_clr{q}") for q in range(2)]
        m.d.sync += [x.eq(f_clear) for x in f_clr_c]
        # snapshot freeze: coupling sums read by the update lanes are frozen while a sweep is issued
        frz_c = [Signal(init=q, name=f"frz{q}") for q in range(2)]
        sig_r = Signal()""")
rep("""            f1_m = f1_mc[hq]; f1_1x = f1_xc[hq]; f_clear_r = f_clr_c[hq]""",
    """            f1_m = f1_mc[hq]; f1_1x = f1_xc[hq]; f_clear_r = f_clr_c[hq]; frz = frz_c[hq]""")
rep("""            Gl = []
            for c in range(NCH):
                Gi = Signal(signed(FW), name=f"G{l}_{c}", reset_less=True)""",
"""            Gl = []
            for c in range(NCH):
                Gi = Signal(signed(FW), name=f"G{l}_{c}", reset_less=True)
                Gs = Signal(signed(FW), name=f"Gs{l}_{c}", reset_less=True)
                Gn = Signal(signed(FW), name=f"Gn{l}_{c}")""")
rep("""                with m.If(f_clear_r):
                    m.d.sync += Gi.eq(0)
                with m.Else():
                    m.d.sync += Gi.eq(ssum[1:FW + 1])
                Gl.append(Gi)""",
"""                m.d.comb += Gn.eq(Mux(f_clear_r, 0, ssum[1:FW + 1]))
                m.d.sync += Gi.eq(Gn)
                with m.If(~frz):
                    m.d.sync += Gs.eq(Gn)
                Gl.append(Gs)""")
rep("""            m.d.comb += gx.eq(gsel.as_unsigned() ^ sig.replicate(FW))
            fsum = Signal(signed(FW), name=f"fsum{l}")
            m.d.comb += fsum.eq((Cat(Const(1, 1), hx.as_unsigned()) + Cat(sig, gx))[1:FW + 1])""",
"""            m.d.comb += gx.eq(gsel.as_unsigned() ^ sig_r.replicate(FW))
            fsum = Signal(signed(FW), name=f"fsum{l}")
            m.d.comb += fsum.eq((Cat(Const(1, 1), hx.as_unsigned()) + Cat(sig_r, gx))[1:FW + 1])""")
rep("""                    pick_en.eq(Mux(imm, Mux(neg_f, iss_cnt == Cn, (iss_cnt + 3) >= Cn), decided)),""",
    """                    pick_en.eq(imm | decided),""")
rep("""                    with m.Elif(hi1 & hi2):
                        m.d.sync += [imm.eq(1), neg_f.eq(1), decided.eq(1)]""",
"""                    with m.Elif(hi1 & hi2):
                        m.d.sync += [imm.eq(1), neg_f.eq(1), decided.eq(1), sig.eq(~sig)]""")
rep("""                with m.If(imm & neg_f & iss_v & (iss_cnt == Cn - 1)):
                    m.d.sync += sig.eq(~sig)
""", "")
rep("""        with m.If(iss_v):
            m.d.sync += [x.eq(Mux(x == Cn - 1, 0, x + 1)) for x in [kreg] + kg]""",
"""        with m.If(iss_v):
            m.d.sync += [x.eq(Mux(x == Cn - 1, 0, x + 1)) for x in [kreg] + kg]
            m.d.sync += [x.eq(kreg != Cn - 1) for x in frz_c]
        with m.If(~frz_c[0]):
            m.d.sync += sig_r.eq(sig)""")
rep("""                kreg.eq(0), sig.eq(0), tv.eq(0),""", """                kreg.eq(0), sig.eq(0), tv.eq(0), *[x.eq(0) for x in frz_c],""")
open("elab.py", "w").write(s)
EOF
grep -n "sig\b" elab.py | head -20; cat header.py elab.py > sbcore.py
(NSP=64 NACT=64 STEPS=40 REST=2 timeout 800 python3 tb.py > t64a.log 2>&1 &)
(NSP=256 BACK=1 STEPS=40 REST=2 DT=20480 C0=8192 timeout 800 python3 tb.py > t256a.log 2>&1 &)
(NSP=256 BACK=1 STEPS=40 REST=1 DT=16384 C0=2048 PEN=1.0 ITEMS=32 NB=4 timeout 800 python3 tb.py > t256b.log 2>&1 &)
NSP=256 BACK=1 STEPS=60 REST=2 DT=1638 C0=2048 ITEMS=32 timeout 800 python3 tb.py; sleep 15; cat t64a.log t256a.log t256b.log
```

Output:

```text
59:        sig = Signal()                    # global sign of stored coupling sums
64:        m.d.sync += [pa_v.eq(pk_v), pa_j.eq(Mux(pk_v, pk_j, ZROW)), pa_m.eq((pk_m ^ sig) & pk_v),
144:            # S0 : select spin, F = h + sig*G
389:                m.d.sync += [m1acc.eq(m10 << 16), jcnt.eq(0), cnt.eq(0), sig.eq(0)]
419:                        m.d.sync += [imm.eq(1), neg_f.eq(1), decided.eq(1), sig.eq(~sig)]
425:                        m.d.sync += [neg_f.eq(1), sig.eq(~sig)]
461:            m.d.sync += sig_r.eq(sig)
467:                kreg.eq(0), sig.eq(0), tv.eq(0), *[x.eq(0) for x in frz_c],
N=256 n=256 steps=60 rest=2 dt=1638 c0=2048 pen=0.25: HW E=-603499 cyc=2370 | MOD E=-603499 flips=448 sum_min=448 | match=True wall=25.2s
N=64 n=64 steps=40 rest=2 dt=8192 c0=2048 pen=0.25: HW E=-89897 cyc=1380 | MOD E=-89897 flips=515 sum_min=515 | match=True wall=24.0s
N=256 n=256 steps=40 rest=2 dt=20480 c0=8192 pen=0.25: HW E=13769127 cyc=1918 | MOD E=13769127 flips=20121 sum_min=323 | match=True wall=21.5s
N=256 n=256 steps=40 rest=1 dt=16384 c0=2048 pen=1.0: HW E=-3566289 cyc=3406 | MOD E=-3566289 flips=3346 sum_min=2510 | match=True wall=30.3s
[20 tool calls and 84 minutes left]
```

### Tool call 11

```bash
cd /work && cat > order.py << 'EOF'
import numpy as np
from stat2 import make_inst
def run(J,h,n_steps,dt,c0,delta,seed,mode):
    rng=np.random.default_rng(seed); n=len(h)
    x=rng.uniform(-.1,.1,n); y=rng.uniform(-.1,.1,n); a=0; ast=delta/n_steps
    risky=np.ones(n,bool); tot=0; C=8
    for t in range(n_steps):
        s_old=np.sign(x)
        f=J@np.sign(x)+h
        y=y+(-(delta-a)*x+c0*f)*dt
        x=x+delta*y*dt
        w=np.abs(x)>1; x[w]=np.sign(x[w]); y[w]=0
        a+=ast
        fl=(np.sign(x)!=s_old)
        # chunk k = spins l*8+k
        flc=fl.reshape(32,8).sum(0)
        rk=risky.reshape(32,8).any(0)
        if mode==0: order=list(range(8))
        else: order=[k for k in range(8) if rk[k]]+[k for k in range(8) if not rk[k]]
        # timing model
        avail=[]
        for p,k in enumerate(order): avail+= [p+4]*flc[k]
        tpick=5; last=None
        for av in sorted(avail):
            tpick=max(tpick,av); last=tpick; tpick+=1
        lastchunk_flips=flc[order[-1]]
        done = C+2
        if last is not None: done=max(done, last+3)
        tot+=done
        u=delta*dt*y
        risky=(np.sign(x+2*u)!=np.sign(x))|(np.abs(x)<1e-3)
    return tot/n_steps
for pen in [0.25,1.0]:
    J,h=make_inst(1,pen=pen)
    for dt in [0.1,0.25,0.5]:
        for c0 in [0.1,0.5,2.0]:
            print(pen,dt,c0, "index:",round(run(J,h,1000,dt,c0,1.0,0,0),2),"risk:",round(run(J,h,1000,dt,c0,1.0,0,1),2))
EOF
sed -i 's/^n=256$/n=256\nif __name__ != "__main__": raise SystemExit/' stat2.py; python3 - << 'EOF'
src=open('/work/stat2.py').read()
src=src.split('n=256')[0]
open('/work/stat2.py','w').write(src)
EOF
timeout 800 python3 order.py
```

Output:

```text
Traceback (most recent call last):
  File "/work/order.py", line 2, in <module>
    from stat2 import make_inst
  File "/work/stat2.py", line 2
    def make_inst(seed, 
                 ^
SyntaxError: '(' was never closed
Exit code 1
[19 tool calls and 84 minutes left]
```

### Tool call 12

```bash
cd /work && python3 - << 'EOF'
s=open('/work/order.py').read()
s=s.replace("from stat2 import make_inst", '''def make_inst(seed, n=256, items=32, nb=(1,4), pen=0.25):
    rng = np.random.default_rng(seed)
    bundles = [rng.choice(items, size=rng.integers(*nb), replace=False) for _ in range(n)]
    v = np.array([rng.uniform(0.5, 1.5) * len(b) for b in bundles]); v = v / v.max() * 0.5
    conf = np.zeros((n, n), bool)
    for i in range(n):
        for j in range(i + 1, n):
            if len(set(bundles[i]) & set(bundles[j])) > 0: conf[i, j] = conf[j, i] = True
    J = np.where(conf, -2208/16384, 0.0)
    h = v / 2 - 0.1348 * conf.sum(1) * pen
    return J, h''')
open('/work/order.py','w').write(s)
EOF
timeout 800 python3 order.py
```

<details>
<summary>Output (19 lines, click to open)</summary>

```text
0.25 0.1 0.1 index: 15.45 risk: 14.76
0.25 0.1 0.5 index: 14.74 risk: 14.0
0.25 0.1 2.0 index: 14.54 risk: 13.68
0.25 0.25 0.1 index: 24.31 risk: 24.15
0.25 0.25 0.5 index: 23.74 risk: 23.62
0.25 0.25 2.0 index: 25.08 risk: 24.9
0.25 0.5 0.1 index: 40.48 risk: 40.46
0.25 0.5 0.5 index: 41.47 risk: 41.45
0.25 0.5 2.0 index: 51.56 risk: 51.55
1.0 0.1 0.1 index: 13.94 risk: 13.13
1.0 0.1 0.5 index: 13.01 risk: 11.84
1.0 0.1 2.0 index: 11.72 risk: 10.66
1.0 0.25 0.1 index: 20.68 risk: 19.99
1.0 0.25 0.5 index: 16.81 risk: 16.06
1.0 0.25 2.0 index: 13.36 risk: 12.67
1.0 0.5 0.1 index: 31.86 risk: 31.49
1.0 0.5 0.5 index: 24.11 risk: 23.84
1.0 0.5 2.0 index: 64.74 risk: 64.54
[18 tool calls and 84 minutes left]
```

</details>

### Tool call 13

```bash
cd /work && cp elab.py elab_v3s.py && python3 - << 'EOF'
s = open("elab.py").read()
def rep(a, b, cnt=1):
    global s
    assert s.count(a) == cnt, (a[:70], s.count(a))
    s = s.replace(a, b)
# remove pa stage
rep("""        pa_v = Signal(); pa_j = Signal(AB, init=ZROW); pa_m = Signal(); pa_1x = Signal()
        f1_v = Signal()
        f1_mc = [Signal(init=q, name=f"f1_m{q}") for q in range(2)]
        f1_xc = [Signal(init=q, name=f"f1_1x{q}") for q in range(2)]
        m.d.sync += [pa_v.eq(pk_v), pa_j.eq(Mux(pk_v, pk_j, ZROW)), pa_m.eq((pk_m ^ sig) & pk_v),
                     pa_1x.eq(pk_1x), f1_v.eq(pa_v)]
        m.d.sync += [x.eq(pa_m) for x in f1_mc] + [x.eq(pa_1x) for x in f1_xc]""",
"""        rd_addr = Signal(AB)
        m.d.comb += rd_addr.eq(Mux(pk_v, pk_j, ZROW))
        f1_v = Signal()
        f1_mc = [Signal(init=q, name=f"f1_m{q}") for q in range(2)]
        f1_xc = [Signal(init=q, name=f"f1_1x{q}") for q in range(2)]
        m.d.sync += f1_v.eq(pk_v)
        m.d.sync += [x.eq((pk_m ^ sig) & pk_v) for x in f1_mc] + [x.eq(pk_1x) for x in f1_xc]""")
rep("jr.addr.eq(pa_j)]", "jr.addr.eq(rd_addr)]")
rep("""                         & ~pa_v & ~f1_v & decided),""", """                         & ~f1_v & decided),""")
# lookahead pick
old_start = s.index("        # ------------------------------------------------------------------ flip table (per chunk)")
old_end = s.index("        fsm_pk_v = Signal(); fsm_pk_j = Signal(JB); fsm_pk_m = Signal()")
new = '''        # ------------------------------------------------------------------ flip table (per chunk)
        def lowest(v, nb):
            lo_ = Signal(len(v))
            m.d.comb += lo_.eq(v & (~v + 1))
            r = Signal(nb)
            for t in range(nb):
                m.d.comb += r[t].eq(Cat(*([lo_[k] for k in range(len(v)) if (k >> t) & 1] + [Const(0, 1)])).any())
            return r
        tA = Array([Signal(P, name=f"tA{k}") for k in range(NCH)])
        tB = Array([Signal(P, name=f"tB{k}") for k in range(NCH)])
        tS = Array([Signal(P, name=f"tS{k}") for k in range(NCH)])
        tAi = Array([Signal(LB, name=f"tAi{k}") for k in range(NCH)])
        tBi = Array([Signal(LB, name=f"tBi{k}") for k in range(NCH)])
        tAm = Array([Signal(name=f"tAm{k}") for k in range(NCH)])
        tBm = Array([Signal(name=f"tBm{k}") for k in range(NCH)])
        tv = Signal(NCH); nzA = Signal(NCH); nzB = Signal(NCH)
        cur_v = Signal(); cur_k = Signal(KB); cur_mask = Signal(P); cur_sgn = Signal(P)
        nx_idx = Signal(LB); nx_m = Signal()
        wr_v = Signal()
        m.d.comb += wr_v.eq(s2_v & ~s2_e)
        effp = Signal(P)
        m.d.comb += effp.eq(Mux(neg_f, mBv, flipv))
        lowA = lowest(flipv, LB)
        lowB = lowest(mBv, LB)
        mA_at = push_sgn.bit_select(lowA, 1)
        mB_at = push_sgn.bit_select(lowB, 1)
        pend = Signal(NCH)
        m.d.comb += pend.eq(tv & Mux(neg_f, nzB, nzA) & decided.replicate(NCH))
        pidx = lowest(pend, KB)
        any_pend = Signal()
        m.d.comb += any_pend.eq(pend != 0)

        oh_n = Signal(P)
        m.d.comb += oh_n.eq(Const(1, P) << nx_idx)
        rest = Signal(P)
        m.d.comb += rest.eq(cur_mask & ~oh_n)
        lr = lowest(rest, LB)
        pick_en = Signal()
        do_pick = Signal()
        m.d.comb += do_pick.eq(cur_v & pick_en)
        need_load = Signal()
        m.d.comb += need_load.eq(~cur_v | (do_pick & (rest == 0)))
        load_tab = Signal(); bypass = Signal()
        m.d.comb += [load_tab.eq(need_load & any_pend),
                     bypass.eq(need_load & ~any_pend & wr_v & decided & imm & (effp != 0))]
        with m.If(need_load):
            with m.If(any_pend):
                m.d.sync += [cur_v.eq(1), cur_k.eq(pidx),
                             cur_mask.eq(Mux(neg_f, tB[pidx], tA[pidx])), cur_sgn.eq(tS[pidx]),
                             nx_idx.eq(Mux(neg_f, tBi[pidx], tAi[pidx])),
                             nx_m.eq(Mux(neg_f, tBm[pidx], tAm[pidx]))]
            with m.Elif(bypass):
                m.d.sync += [cur_v.eq(1), cur_k.eq(s2_k), cur_mask.eq(effp), cur_sgn.eq(push_sgn),
                             nx_idx.eq(Mux(neg_f, lowB, lowA)), nx_m.eq(Mux(neg_f, mB_at, mA_at))]
            with m.Else():
                m.d.sync += cur_v.eq(0)
        with m.Elif(do_pick):
            m.d.sync += [cur_mask.eq(rest), nx_idx.eq(lr), nx_m.eq(cur_sgn.bit_select(lr, 1))]
        with m.If(wr_v):
            m.d.sync += [tA[s2_k].eq(flipv), tB[s2_k].eq(mBv), tS[s2_k].eq(push_sgn),
                         tAi[s2_k].eq(lowA), tBi[s2_k].eq(lowB), tAm[s2_k].eq(mA_at), tBm[s2_k].eq(mB_at)]
        for k in range(NCH):
            with m.If(wr_v & (s2_k == k)):
                m.d.sync += [nzA[k].eq(flipv != 0), nzB[k].eq(mBv != 0), tv[k].eq(~bypass)]
            with m.Elif(load_tab & (pidx == k)):
                m.d.sync += tv[k].eq(0)

'''
s = s[:old_start] + new + s[old_end:]
rep("""            pk_j.eq(Mux(do_pick, Cat(cur_k, bidx), fsm_pk_j)),
            pk_m.eq(Mux(do_pick, cur_sgn.bit_select(bidx, 1), fsm_pk_m)),""",
"""            pk_j.eq(Mux(do_pick, Cat(cur_k, nx_idx), fsm_pk_j)),
            pk_m.eq(Mux(do_pick, nx_m, fsm_pk_m)),""")
open("elab.py", "w").write(s)
EOF
cat header.py elab.py > sbcore.py
(NSP=64 NACT=45 STEPS=50 REST=3 C0=8192 timeout 800 python3 tb.py > t64a.log 2>&1 &)
(NSP=256 BACK=1 STEPS=40 REST=2 DT=20480 C0=8192 timeout 800 python3 tb.py > t256a.log 2>&1 &)
(NSP=256 BACK=1 STEPS=40 REST=1 DT=16384 C0=2048 PEN=1.0 ITEMS=32 NB=4 timeout 800 python3 tb.py > t256b.log 2>&1 &)
NSP=256 BACK=1 STEPS=60 REST=2 DT=1638 C0=2048 ITEMS=32 timeout 800 python3 tb.py; sleep 15; cat t64a.log t256a.log t256b.log
```

Output:

```text
N=256 n=256 steps=60 rest=2 dt=1638 c0=2048 pen=0.25: HW E=-603499 cyc=2280 | MOD E=-603499 flips=448 sum_min=448 | match=True wall=26.7s
N=64 n=45 steps=50 rest=3 dt=8192 c0=8192 pen=0.25: HW E=-84781 cyc=1805 | MOD E=-84781 flips=619 sum_min=619 | match=True wall=27.3s
N=256 n=256 steps=40 rest=2 dt=20480 c0=8192 pen=0.25: HW E=13769127 cyc=1911 | MOD E=13769127 flips=20121 sum_min=323 | match=True wall=23.6s
N=256 n=256 steps=40 rest=1 dt=16384 c0=2048 pen=1.0: HW E=-3566289 cyc=3366 | MOD E=-3566289 flips=3346 sum_min=2510 | match=True wall=35.4s
[17 tool calls and 83 minutes left]
```

### Tool call 14

```bash
cd /work && cp elab.py elab_v3p.py && python3 - << 'EOF'
s = open("elab.py").read()
def rep(a, b, cnt=1):
    global s
    assert s.count(a) == cnt, (a[:70], s.count(a))
    s = s.replace(a, b)
rep("""        def lowest(v, nb):
            lo_ = Signal(len(v))
            m.d.comb += lo_.eq(v & (~v + 1))
            r = Signal(nb)
            for t in range(nb):
                m.d.comb += r[t].eq(Cat(*([lo_[k] for k in range(len(v)) if (k >> t) & 1] + [Const(0, 1)])).any())
            return r""", """        def lowest(v, nb, sgn=None):
            lo_ = Signal(len(v))
            m.d.comb += lo_.eq(v & (~v + 1))
            r = Signal(nb)
            for t in range(nb):
                m.d.comb += r[t].eq(Cat(*([lo_[k] for k in range(len(v)) if (k >> t) & 1] + [Const(0, 1)])).any())
            if sgn is None:
                return r
            sb = Signal()
            m.d.comb += sb.eq((lo_ & sgn).any())
            return r, sb""")
rep("""        lowA = lowest(flipv, LB)
        lowB = lowest(mBv, LB)
        mA_at = push_sgn.bit_select(lowA, 1)
        mB_at = push_sgn.bit_select(lowB, 1)""", """        lowA, mA_at = lowest(flipv, LB, push_sgn)
        lowB, mB_at = lowest(mBv, LB, push_sgn)""")
rep("""        lr = lowest(rest, LB)""", """        lr, lrm = lowest(rest, LB, cur_sgn)""")
rep("""nx_m.eq(cur_sgn.bit_select(lr, 1))]""", """nx_m.eq(lrm)]""")
open("elab.py", "w").write(s)
EOF
cat header.py elab.py > sbcore.py
(NSP=64 NACT=64 STEPS=40 REST=2 timeout 800 python3 tb.py > r1.log 2>&1 &) ; (NSP=256 BACK=1 NACT=200 STEPS=40 REST=2 DT=16384 C0=2048 PEN=1.0 NB=4 ITEMS=32 timeout 800 python3 tb.py > r2.log 2>&1 &); (NSP=256 BACK=1 STEPS=0 REST=0 SEED=0 timeout 800 python3 tb.py > r3.log 2>&1 &); (NSP=256 BACK=1 STEPS=30 REST=3 DT=20480 C0=2048 PEN=1.0 NB=4 ITEMS=32 SEED=0 timeout 800 python3 tb.py > r4.log 2>&1 &); python3 gen.py && (timeout 840 yosys -q -p "read_rtlil top.il; synth_ecp5 -top top; tee -o stat.txt stat" > yosys.log 2>&1); grep -E "DP16KD|MULT18|LUT4|TRELLIS_FF|CCU2C|DPR16|PFUMX|L6MUX|cells" stat.txt | head -20; sleep 1; cat r1.log r2.log r3.log r4.log
```

Output:

```text
    65641 cells
     8582   CCU2C
      128   DP16KD
       53   L6MUX21
    28020   LUT4
      129   MULT18X18D
     1148   PFUMX
      576   TRELLIS_DPR16X4
    27005   TRELLIS_FF
N=64 n=64 steps=40 rest=2 dt=8192 c0=2048 pen=0.25: HW E=-89897 cyc=1302 | MOD E=-89897 flips=515 sum_min=515 | match=True wall=26.4s
N=256 n=200 steps=40 rest=2 dt=16384 c0=2048 pen=1.0: HW E=-3180249 cyc=3952 | MOD E=-3180249 flips=2715 sum_min=2663 | match=True wall=40.4s
N=256 n=256 steps=0 rest=0 dt=8192 c0=2048 pen=0.25: HW E=-79041 cyc=473 | MOD E=-79041 flips=0 sum_min=0.0 | match=True wall=6.7s
N=256 n=256 steps=30 rest=3 dt=20480 c0=2048 pen=1.0: HW E=3703791 cyc=6468 | MOD E=3703791 flips=18520 sum_min=4506 | match=True wall=62.7s
[16 tool calls and 81 minutes left]
```

### Tool call 15

```bash
cd /work && python3 - << 'EOF'
s = open("elab.py").read()
a = """                m.d.comb += Gn.eq(Mux(f_clear_r, 0, ssum[1:FW + 1]))
                m.d.sync += Gi.eq(Gn)
                with m.If(~frz):
                    m.d.sync += Gs.eq(Gn)"""
b = """                m.d.comb += Gn.eq(ssum[1:FW + 1])
                with m.If(f_clear_r):
                    m.d.sync += Gi.eq(0)
                with m.Else():
                    m.d.sync += Gi.eq(Gn)
                with m.If(f_clear_r):
                    m.d.sync += Gs.eq(0)
                with m.Elif(~frz):
                    m.d.sync += Gs.eq(Gn)"""
assert s.count(a) == 1
s = s.replace(a, b)
open("elab.py", "w").write(s)
EOF
cat header.py elab.py > sbcore.py
(NSP=64 NACT=45 STEPS=50 REST=3 C0=8192 timeout 800 python3 tb.py > r1.log 2>&1 &) ; (NSP=256 BACK=1 STEPS=40 REST=1 DT=16384 C0=2048 PEN=1.0 ITEMS=32 NB=4 timeout 800 python3 tb.py > r2.log 2>&1 &); (NSP=256 BACK=1 STEPS=60 REST=2 DT=1638 C0=2048 ITEMS=32 timeout 800 python3 tb.py > r3.log 2>&1 &); python3 gen.py && (timeout 840 yosys -q -p "read_rtlil top.il; synth_ecp5 -top top; tee -o stat.txt stat" > yosys.log 2>&1); grep -E "DP16KD|MULT18|LUT4|TRELLIS_FF|CCU2C|DPR16|PFUMX|L6MUX|cells" stat.txt | head -20; sleep 1; cat r1.log r2.log r3.log
```

Output:

```text
    59176 cells
     8582   CCU2C
      128   DP16KD
       42   L6MUX21
    21599   LUT4
      129   MULT18X18D
     1115   PFUMX
      576   TRELLIS_DPR16X4
    27005   TRELLIS_FF
N=64 n=45 steps=50 rest=3 dt=8192 c0=8192 pen=0.25: HW E=-84781 cyc=1805 | MOD E=-84781 flips=619 sum_min=619 | match=True wall=27.7s
N=256 n=256 steps=40 rest=1 dt=16384 c0=2048 pen=1.0: HW E=-3566289 cyc=3366 | MOD E=-3566289 flips=3346 sum_min=2510 | match=True wall=36.1s
N=256 n=256 steps=60 rest=2 dt=1638 c0=2048 pen=0.25: HW E=-603499 cyc=2280 | MOD E=-603499 flips=448 sum_min=448 | match=True wall=27.7s
[15 tool calls and 80 minutes left]
```

### Tool call 16

```bash
cd /work && cp elab.py elab_v3q.py && python3 - << 'EOF'
s = open("elab.py").read()
def rep(a, b, cnt=1):
    global s
    assert s.count(a) == cnt, (a[:70], s.count(a))
    s = s.replace(a, b)
rep("""        s2_v = Signal(); s2_k = Signal(KB); s2_e = Signal()
        m.d.sync += [s0_v.eq(iss_v), s0_k.eq(kreg), s0_e.eq(iss_e),
                     s1_v.eq(s0_v), s1_k.eq(s0_k), s1_e.eq(s0_e),
                     s2_v.eq(s1_v), s2_k.eq(s1_k), s2_e.eq(s1_e)]""",
"""        s2_v = Signal(); s2_k = Signal(KB); s2_e = Signal()
        iss_last = Signal(); s0_l = Signal(); s1_l = Signal(); s2_l = Signal()
        m.d.sync += [s0_v.eq(iss_v), s0_k.eq(kreg), s0_e.eq(iss_e),
                     s1_v.eq(s0_v), s1_k.eq(s0_k), s1_e.eq(s0_e),
                     s2_v.eq(s1_v), s2_k.eq(s1_k), s2_e.eq(s1_e),
                     s0_l.eq(iss_v & iss_last), s1_l.eq(s0_l), s2_l.eq(s1_l)]
        Cmask = Signal(NCH)
        isd = Signal(NCH)
        rk = Signal(NCH, init=(1 << NCH) - 1)
        risky = Signal(P)""")
rep("""            chg = neg ^ s2_xs""", """            chg = neg ^ s2_xs
            xt = Signal(signed(XW - XF + 9), name=f"xt{l}")
            ut = Signal(signed(UW - XF + 9), name=f"ut{l}")
            m.d.comb += [xt.eq(x_out[XF - 8:XW]), ut.eq(u_out[XF - 9:UW])]
            m.d.comb += risky[l].eq(s2_a & ((xt + ut)[-1] ^ x_out[-1]))""")
rep("""fpl.eq(s2_v & ~s2_e & (s2_k == Cn - 1))]""", """fpl.eq(s2_v & ~s2_e & s2_l)]""")
rep("""            early.eq(wr_v & (s2_k == Cn - 1) & imm & decided & (effp == 0) & (Cn > 1)),""",
    """            early.eq(wr_v & s2_l & imm & decided & (effp == 0) & (Cn > 1)),""")
rep("""        with m.If(iss_v):
            m.d.sync += [x.eq(Mux(x == Cn - 1, 0, x + 1)) for x in [kreg] + kg]
            m.d.sync += [x.eq(kreg != Cn - 1) for x in frz_c]""",
"""        cur_oh = Signal(NCH)
        m.d.comb += cur_oh.eq(Const(1, NCH) << kreg)
        isd_after = Signal(NCH)
        m.d.comb += isd_after.eq(Mux(step_done, cur_oh, isd | Mux(iss_v, cur_oh, 0)))
        avail = Signal(NCH)
        m.d.comb += avail.eq(Cmask & ~isd_after)
        nsrc = Signal(NCH)
        m.d.comb += nsrc.eq(Mux(Cn > 1, Cmask & ~cur_oh, Cmask))
        src = Signal(NCH)
        m.d.comb += src.eq(Mux(avail != 0, Mux((avail & rk) != 0, avail & rk, avail),
                               Mux((nsrc & rk) != 0, nsrc & rk, nsrc)))
        knext = lowest(src, KB)
        m.d.comb += iss_last.eq(avail == 0)
        with m.If(iss_v):
            m.d.sync += [x.eq(knext) for x in [kreg] + kg]
            m.d.sync += isd.eq(isd_after)
            m.d.sync += [x.eq(~iss_last) for x in frz_c]
        with m.If(wr_v):
            m.d.sync += rk.bit_select(s2_k, 1).eq(risky != 0)""")
rep("""                m.d.sync += [m1acc.eq(m10 << 16), jcnt.eq(0), cnt.eq(0), sig.eq(0)]""",
    """                m.d.sync += [m1acc.eq(m10 << 16), jcnt.eq(0), cnt.eq(0), sig.eq(0), rk.eq((1 << NCH) - 1)]""")
rep("""                with m.If(cnt == 1):
                    m.d.sync += [iss_cnt.eq(0), sc.eq(0)]""", """                with m.If(cnt == 1):
                    m.d.sync += [iss_cnt.eq(0), sc.eq(0), isd.eq(0), kreg.eq(0)]
                    m.d.sync += [x.eq(0) for x in kg]""")
rep("""                    with m.If(last):
                        m.d.sync += [state.eq(S_FE), iss_cnt.eq(0)]""", """                    with m.If(last):
                        m.d.sync += [state.eq(S_FE), iss_cnt.eq(0), isd.eq(0)]""")
rep("""                kreg.eq(0), sig.eq(0), tv.eq(0),""", """                kreg.eq(0), sig.eq(0), tv.eq(0), isd.eq(0),
                Cmask.eq(Cat(*[n_eff > k for k in range(NCH)])),""")
open("elab.py", "w").write(s)
EOF
cat header.py elab.py > sbcore.py
(NSP=64 NACT=45 STEPS=50 REST=3 C0=8192 timeout 800 python3 tb.py > r1.log 2>&1 &) ; (NSP=256 BACK=1 STEPS=40 REST=1 DT=16384 C0=2048 PEN=1.0 ITEMS=32 NB=4 timeout 800 python3 tb.py > r2.log 2>&1 &); (NSP=256 BACK=1 STEPS=400 REST=1 DT=1638 C0=8192 PEN=1.0 NB=4 ITEMS=32 timeout 800 python3 tb.py > r4.log 2>&1 &); NSP=256 BACK=1 STEPS=400 REST=1 DT=1638 C0=2048 ITEMS=32 timeout 800 python3 tb.py; sleep 5; cat r1.log r2.log r4.log
```

Output:

```text
N=256 n=256 steps=400 rest=1 dt=1638 c0=2048 pen=0.25: HW E=-285261 cyc=6000 | MOD E=-285261 flips=2694 sum_min=2694 | match=True wall=64.1s
N=64 n=45 steps=50 rest=3 dt=8192 c0=8192 pen=0.25: HW E=-84781 cyc=1805 | MOD E=-84781 flips=619 sum_min=619 | match=True wall=30.1s
N=256 n=256 steps=40 rest=1 dt=16384 c0=2048 pen=1.0: HW E=-3566289 cyc=3366 | MOD E=-3566289 flips=3346 sum_min=2510 | match=True wall=46.9s
N=256 n=256 steps=400 rest=1 dt=1638 c0=8192 pen=1.0: HW E=-3888785 cyc=4737 | MOD E=-3888785 flips=436 sum_min=436 | match=True wall=62.2s
[14 tool calls and 79 minutes left]
```

### Tool call 17

```bash
cd /work && cat header.py elab_v3q.py > sbcore_a.py && (NSP=256 BACK=1 STEPS=400 REST=1 DT=1638 C0=2048 ITEMS=32 timeout 800 python3 tb_a.py > q1.log 2>&1 &) ; (NSP=256 BACK=1 STEPS=400 REST=1 DT=1638 C0=8192 PEN=1.0 NB=4 ITEMS=32 timeout 800 python3 tb_a.py > q2.log 2>&1 &); python3 gen.py && (timeout 840 yosys -q -p "read_rtlil top.il; synth_ecp5 -top top; tee -o stat.txt stat" > yosys.log 2>&1); grep -E "DP16KD|MULT18|LUT4|TRELLIS_FF|CCU2C|DPR16|PFUMX|L6MUX|cells" stat.txt | head -20; sleep 20; cat q1.log q2.log
```

Output:

```text
    60238 cells
     8810   CCU2C
      128   DP16KD
       22   L6MUX21
    22428   LUT4
      129   MULT18X18D
     1130   PFUMX
      576   TRELLIS_DPR16X4
    27015   TRELLIS_FF
N=256 n=256 steps=400 rest=1 dt=1638 c0=2048 pen=0.25: HW E=-285261 cyc=6000 | MOD E=-285261 flips=2694 sum_min=2694 | match=True wall=61.8s
N=256 n=256 steps=400 rest=1 dt=1638 c0=8192 pen=1.0: HW E=-3888785 cyc=4737 | MOD E=-3888785 flips=436 sum_min=436 | match=True wall=55.0s
[13 tool calls and 77 minutes left]
```

### Tool call 18

```bash
cd /work && cp elab_v3q.py elab.py && python3 - << 'EOF'
s = open("elab.py").read()
def rep(a, b, cnt=1):
    global s
    assert s.count(a) == cnt, (a[:70], s.count(a))
    s = s.replace(a, b)
rep("""                with m.If(step_done):
                    m.d.sync += [iss_cnt.eq(1), sc.eq(sc + 1), m1acc.eq(m1acc - dm)]
                    m.d.sync += [x.eq(M1_next) for x in M1g]""",
"""                with m.If(step_done):
                    m.d.sync += iss_cnt.eq(1)
                    m.d.sync += [x.eq(M1_next) for x in M1g]""")
rep("""        with m.If(step_done):
            m.d.sync += tv.eq(0)
""", """        step_done_r = Signal()
        m.d.sync += step_done_r.eq(step_done & (state == S_STEP))
        with m.If(step_done_r):
            m.d.sync += [tv.eq(0), sc.eq(sc + 1), m1acc.eq(m1acc - dm)]
""")
open("elab.py", "w").write(s)
EOF
grep -n "step_done_r\|last.eq" elab.py | head; cat header.py elab.py > sbcore.py
(NSP=64 NACT=45 STEPS=50 REST=3 C0=8192 timeout 800 python3 tb.py > r1.log 2>&1 &) ; (NSP=256 BACK=1 STEPS=40 REST=1 DT=16384 C0=2048 PEN=1.0 ITEMS=32 NB=4 timeout 800 python3 tb.py > r2.log 2>&1 &); (NSP=256 BACK=1 STEPS=40 REST=2 DT=20480 C0=8192 timeout 800 python3 tb.py > r3.log 2>&1 &); NSP=256 BACK=1 STEPS=60 REST=2 DT=1638 C0=2048 ITEMS=32 timeout 800 python3 tb.py; sleep 25; cat r1.log r2.log r3.log
```

Output:

```text
364:            last.eq((sc + 1) >= self.n_steps),
483:        step_done_r = Signal()
484:        m.d.sync += step_done_r.eq(step_done & (state == S_STEP))
485:        with m.If(step_done_r):
N=256 n=256 steps=60 rest=2 dt=1638 c0=2048 pen=0.25: HW E=-603499 cyc=2280 | MOD E=-603499 flips=448 sum_min=448 | match=True wall=27.0s
N=64 n=45 steps=50 rest=3 dt=8192 c0=8192 pen=0.25: HW E=-84781 cyc=1805 | MOD E=-84781 flips=619 sum_min=619 | match=True wall=26.5s
N=256 n=256 steps=40 rest=1 dt=16384 c0=2048 pen=1.0: HW E=-3566289 cyc=3366 | MOD E=-3566289 flips=3346 sum_min=2510 | match=True wall=34.7s
N=256 n=256 steps=40 rest=2 dt=20480 c0=8192 pen=0.25: HW E=13769127 cyc=1911 | MOD E=13769127 flips=20121 sum_min=323 | match=True wall=23.1s
[12 tool calls and 76 minutes left]
```

### Tool call 19

```bash
cd /work && (NSP=64 NACT=64 STEPS=40 REST=2 timeout 800 python3 tb.py > e1.log 2>&1 &) ; (NSP=256 BACK=1 NACT=200 STEPS=40 REST=2 DT=16384 C0=2048 PEN=1.0 NB=4 ITEMS=32 timeout 800 python3 tb.py > e2.log 2>&1 &); (NSP=256 BACK=1 STEPS=0 REST=0 SEED=0 timeout 800 python3 tb.py > e3.log 2>&1 &); (NSP=256 BACK=1 NACT=5 STEPS=20 REST=2 DT=8192 timeout 800 python3 tb.py > e4.log 2>&1 &); python3 gen.py && (timeout 840 yosys -q -p "read_rtlil top.il; synth_ecp5 -top top; tee -o stat.txt stat" > yosys.log 2>&1); grep -E "DP16KD|MULT18|LUT4|TRELLIS_FF|CCU2C|DPR16|cells" stat.txt | head; sleep 15; cat e1.log e2.log e3.log e4.log
```

Output:

```text
    59187 cells
     8582   CCU2C
      128   DP16KD
    21594   LUT4
      129   MULT18X18D
      576   TRELLIS_DPR16X4
    27006   TRELLIS_FF
N=64 n=64 steps=40 rest=2 dt=8192 c0=2048 pen=0.25: HW E=-89897 cyc=1302 | MOD E=-89897 flips=515 sum_min=515 | match=True wall=19.6s
N=256 n=200 steps=40 rest=2 dt=16384 c0=2048 pen=1.0: HW E=-3180249 cyc=3952 | MOD E=-3180249 flips=2715 sum_min=2663 | match=True wall=33.9s
N=256 n=256 steps=0 rest=0 dt=8192 c0=2048 pen=0.25: HW E=-79041 cyc=473 | MOD E=-79041 flips=0 sum_min=0.0 | match=True wall=6.0s
N=256 n=5 steps=20 rest=2 dt=8192 c0=2048 pen=0.25: HW E=-87540 cyc=554 | MOD E=-87540 flips=5 sum_min=5 | match=True wall=6.8s
[11 tool calls and 75 minutes left]
```

### Tool call 20

```bash
cd /work && cp elab.py elab_v3_final.py && wc -l elab.py && sed -n 1,250p elab.py
```

<details>
<summary>Output (252 lines, click to open)</summary>

```text
498 elab.py
    def elaborate(self, platform):
        m = Module()
        from amaranth.hdl import Const, unsigned, Array

        N = N_SPINS
        P = 32 if N >= 32 else N          # lanes; lane l owns spins l*NCH .. l*NCH+NCH-1
        NCH = N // P                      # spins per lane = chunks per sweep
        KB = max(1, (NCH - 1).bit_length())
        LB = max(1, (P - 1).bit_length())
        JB = max(1, (N - 1).bit_length())
        W = FXP_W
        LW = NCH * W                      # per-lane J word (NCH columns)
        DEPTH = 2 * N                     # rows 0..N-1 = J, last row stays zero
        AB = (DEPTH - 1).bit_length()
        ZROW = DEPTH - 1
        FW = 25                           # coupling-sum accumulator, Q10.14
        XF = 24                           # x / u fractional bits
        XW = XF + 3
        UW = XF + 4
        MW = 35                           # M1/M2 Q6.29
        ONE = 1 << XF
        NG = 4 if P >= 4 else 1           # replicated scalar groups
        GL = P // NG

        def sat(v, width):
            vw = len(v)
            if vw <= width:
                return v
            hi = v[width - 1:]
            ok = (hi == 0) | (hi == (1 << (vw - width + 1)) - 1)
            return Mux(ok, v[0:width],
                       Mux(v[-1], Const(1 << (width - 1), width), Const((1 << (width - 1)) - 1, width)))

        def tree_sum(vals):
            vals = list(vals)
            while len(vals) > 1:
                nv = [vals[a] + vals[a + 1] for a in range(0, len(vals) - 1, 2)]
                if len(vals) % 2:
                    nv.append(vals[-1])
                vals = nv
            return vals[0]

        # ------------------------------------------------------------------ load port (registered)
        ld_en = Signal(); ld_idx = Signal(17); ld_dat = Signal(W); ld_tgt = Signal()
        m.d.sync += [ld_en.eq(self.ld_en), ld_idx.eq(self.ld_index), ld_dat.eq(self.ld_data),
                     ld_tgt.eq(self.ld_target)]
        col = ld_idx[0:JB]
        row = ld_idx[JB:2 * JB]
        slot = col[0:KB]
        lane = col[KB:JB]
        jwe = Signal(); hwe = Signal()
        m.d.comb += [jwe.eq(ld_en & ~ld_tgt & (ld_idx < J_COUNT)),
                     hwe.eq(ld_en & ld_tgt & (ld_idx < H_COUNT))]
        oh = Signal(NCH)
        m.d.comb += oh.eq(Const(1, NCH) << slot)

        # ------------------------------------------------------------------ pick / row-read pipeline
        pk_v = Signal(); pk_j = Signal(JB); pk_m = Signal(); pk_1x = Signal()
        sig = Signal()                    # global sign of stored coupling sums
        rd_addr = Signal(AB)
        m.d.comb += rd_addr.eq(Mux(pk_v, pk_j, ZROW))
        f1_v = Signal()
        f1_mc = [Signal(init=q, name=f"f1_m{q}") for q in range(2)]
        f1_xc = [Signal(init=q, name=f"f1_1x{q}") for q in range(2)]
        m.d.sync += f1_v.eq(pk_v)
        m.d.sync += [x.eq((pk_m ^ sig) & pk_v) for x in f1_mc] + [x.eq(pk_1x) for x in f1_xc]
        f_clear = Signal()
        f_clr_c = [Signal(init=q, name=f"f_clr{q}") for q in range(2)]
        m.d.sync += [x.eq(f_clear) for x in f_clr_c]
        # snapshot freeze: coupling sums read by the update lanes are frozen while a sweep is issued
        frz_c = [Signal(init=q, name=f"frz{q}") for q in range(2)]
        sig_r = Signal()

        # ------------------------------------------------------------------ control / shared regs
        actv = Signal(N)
        Cn = Signal(range(NCH + 1))
        n_eff = Signal(range(N + 1))
        m.d.comb += n_eff.eq(Mux(self.n_spins > N, N, self.n_spins))

        iss_v = Signal(); iss_e = Signal()
        kreg = Signal(KB)
        kg = [Signal(KB, init=(g + 1) % (1 << KB), name=f"kg{g}") for g in range(NG)]
        s0_v = Signal(); s0_k = Signal(KB); s0_e = Signal()
        s1_v = Signal(); s1_k = Signal(KB); s1_e = Signal()
        s2_v = Signal(); s2_k = Signal(KB); s2_e = Signal()
        m.d.sync += [s0_v.eq(iss_v), s0_k.eq(kreg), s0_e.eq(iss_e),
                     s1_v.eq(s0_v), s1_k.eq(s0_k), s1_e.eq(s0_e),
                     s2_v.eq(s1_v), s2_k.eq(s1_k), s2_e.eq(s1_e)]
        M1g = [Signal(signed(MW), init=g + 1, name=f"M1g{g}") for g in range(NG)]
        M2g = [Signal(signed(MW), init=g + 1, name=f"M2g{g}") for g in range(NG)]

        iw_v = Signal(); iw_j = Signal(JB); iw_x = Signal(signed(XW)); iw_y = Signal(signed(16))
        K1_18 = Signal(signed(18))
        iw_u = Signal(signed(UW))
        m.d.comb += iw_u.eq((K1_18 * iw_y) >> 4)

        mBv = Signal(P); push_sgn = Signal(P); flipv = Signal(P)
        sp_cur = Signal(N)
        eclr = Signal(); eshift = Signal()
        eacc = [Signal(signed(29), name=f"eacc{l}") for l in range(P)]

        for l in range(P):
            g = l // GL
            hq = (2 * l) // P
            f1_m = f1_mc[hq]; f1_1x = f1_xc[hq]; f_clear_r = f_clr_c[hq]; frz = frz_c[hq]
            kl = kg[g]
            # J columns l*NCH.. of every row, plus h slice and x/u state
            jm = Memory(shape=unsigned(LW), depth=DEPTH, init=[])
            m.submodules[f"jm{l}"] = jm
            jw = jm.write_port(granularity=W)
            jr = jm.read_port()
            m.d.comb += [jw.addr.eq(row), jw.data.eq(ld_dat.replicate(NCH)),
                         jw.en.eq(Mux(jwe & (lane == l), oh, 0)), jr.addr.eq(rd_addr)]
            hm = Memory(shape=unsigned(W), depth=NCH, init=[])
            m.submodules[f"hm{l}"] = hm
            hw = hm.write_port()
            hr = hm.read_port(domain="comb")
            m.d.comb += [hw.addr.eq(slot), hw.data.eq(ld_dat), hw.en.eq(hwe & (lane == l)),
                         hr.addr.eq(kl)]
            lm = Memory(shape=unsigned(XW + UW), depth=NCH, init=[])
            m.submodules[f"lm{l}"] = lm
            lr = lm.read_port(domain="comb")
            lw = lm.write_port()
            m.d.comb += lr.addr.eq(kl)

            # coupling-sum accumulators (local to this lane)
            Gl = []
            for c in range(NCH):
                Gi = Signal(signed(FW), name=f"G{l}_{c}", reset_less=True)
                Gs = Signal(signed(FW), name=f"Gs{l}_{c}", reset_less=True)
                Gn = Signal(signed(FW), name=f"Gn{l}_{c}")
                jv = jr.data[c * W:(c + 1) * W].as_signed()
                op = Signal(signed(FW), name=f"op{l}_{c}")
                m.d.comb += op.eq(Mux(f1_1x, jv, jv << 1))
                opx = Signal(FW, name=f"opx{l}_{c}")
                m.d.comb += opx.eq(op.as_unsigned() ^ f1_m.replicate(FW))
                ssum = Cat(Const(1, 1), Gi.as_unsigned()) + Cat(f1_m, opx)
                m.d.comb += Gn.eq(ssum[1:FW + 1])
                with m.If(f_clear_r):
                    m.d.sync += Gi.eq(0)
                with m.Else():
                    m.d.sync += Gi.eq(Gn)
                with m.If(f_clear_r):
                    m.d.sync += Gs.eq(0)
                with m.Elif(~frz):
                    m.d.sync += Gs.eq(Gn)
                Gl.append(Gs)

            # S0 : select spin, F = h + sig*G
            gsel = Signal(signed(FW), name=f"gsel{l}")
            m.d.comb += gsel.eq(Array(Gl)[kl])
            hx = Signal(signed(FW), name=f"hx{l}")
            m.d.comb += hx.eq(hr.data.as_signed())
            gx = Signal(FW, name=f"gx{l}")
            m.d.comb += gx.eq(gsel.as_unsigned() ^ sig_r.replicate(FW))
            fsum = Signal(signed(FW), name=f"fsum{l}")
            m.d.comb += fsum.eq((Cat(Const(1, 1), hx.as_unsigned()) + Cat(sig_r, gx))[1:FW + 1])
            asel = Array([actv[l * NCH + k] for k in range(NCH)])[kl]
            s0_F = Signal(signed(FW), name=f"s0_F{l}", reset_less=True)
            s0_F18 = Signal(signed(18), name=f"s0_F18_{l}", reset_less=True)
            s0_h = Signal(signed(W), name=f"s0_h{l}", reset_less=True)
            s0_x = Signal(signed(XW), name=f"s0_x{l}", reset_less=True)
            s0_u = Signal(signed(UW), name=f"s0_u{l}", reset_less=True)
            s0_a = Signal(name=f"s0_a{l}", reset_less=True)
            m.d.sync += [s0_F.eq(fsum), s0_F18.eq(sat(fsum >> 3, 18)), s0_h.eq(hr.data),
                         s0_x.eq(lr.data[0:XW]), s0_u.eq(lr.data[XW:XW + UW]), s0_a.eq(asel)]
            for k in range(NCH):
                with m.If(s0_v & s0_e & (s0_k == k)):
                    m.d.sync += sp_cur[l * NCH + k].eq(~s0_x[-1] & s0_a)

            # energy accumulator (local), reduced by a neighbour chain
            ev = Signal(signed(29), name=f"ev{l}")
            m.d.comb += ev.eq(s0_F + s0_h)
            eneg = s0_x[-1]
            evx = Signal(29, name=f"evx{l}")
            m.d.comb += evx.eq(ev.as_unsigned() ^ eneg.replicate(29))
            esum = (Cat(Const(1, 1), eacc[l].as_unsigned()) + Cat(eneg, evx))[1:30]
            with m.If(eclr):
                m.d.sync += eacc[l].eq(0)
            with m.Elif(eshift):
                m.d.sync += eacc[l].eq(eacc[l + 1] if l + 1 < P else 0)
            with m.Elif(s0_v & s0_e & s0_a):
                m.d.sync += eacc[l].eq(esum)

            # S1 : multipliers
            s1_p1 = Signal(signed(MW + 18), name=f"s1_p1_{l}", reset_less=True)
            s1_p2 = Signal(signed(MW + 18), name=f"s1_p2_{l}", reset_less=True)
            s1_xu = Signal(signed(XW + 2), name=f"s1_xu{l}", reset_less=True)
            s1_u = Signal(signed(UW), name=f"s1_u{l}", reset_less=True)
            s1_xs = Signal(name=f"s1_xs{l}", reset_less=True)
            s1_a = Signal(name=f"s1_a{l}", reset_less=True)
            xq = s0_x[XF - 16:XF + 2].as_signed()
            m.d.sync += [s1_p1.eq(M1g[g] * xq), s1_p2.eq(M2g[g] * s0_F18),
                         s1_xu.eq(s0_x + s0_u), s1_u.eq(s0_u), s1_xs.eq(s0_x[-1]), s1_a.eq(s0_a)]
            # S2 : momentum / position
            d = (s1_p2 >> 16) - (s1_p1 >> 21)
            s2_un = Signal(signed(40), name=f"s2_un{l}", reset_less=True)
            s2_xn = Signal(signed(40), name=f"s2_xn{l}", reset_less=True)
            s2_xs = Signal(name=f"s2_xs{l}", reset_less=True)
            s2_a = Signal(name=f"s2_a{l}", reset_less=True)
            m.d.sync += [s2_un.eq(s1_u + d), s2_xn.eq(s1_xu + d), s2_xs.eq(s1_xs), s2_a.eq(s1_a)]
            # S3 : wall, write-back, flip detect
            top = s2_xn[XF:40]
            neg = s2_xn[39]
            lo = Signal(name=f"lo{l}"); hi = Signal(name=f"hi{l}")
            m.d.comb += [lo.eq(neg & ~(top == (1 << (40 - XF)) - 1)),
                         hi.eq(~neg & ~((top == 0) | ((top == 1) & (s2_xn[0:XF] == 0))))]
            x_out = Signal(signed(XW), name=f"x_out{l}")
            u_out = Signal(signed(UW), name=f"u_out{l}")
            m.d.comb += [x_out.eq(Mux(hi, ONE, Mux(lo, -ONE, s2_xn))),
                         u_out.eq(Mux(hi | lo, 0, s2_un))]
            chg = neg ^ s2_xs
            m.d.comb += [flipv[l].eq(s2_a & chg), mBv[l].eq(s2_a & ~chg), push_sgn[l].eq(neg)]
            with m.If(iw_v & (iw_j[KB:JB] == l)):
                m.d.comb += [lw.addr.eq(iw_j[0:KB]), lw.data.eq(Cat(iw_x, iw_u)), lw.en.eq(1)]
            with m.Else():
                m.d.comb += [lw.addr.eq(s2_k), lw.data.eq(Cat(x_out, u_out)),
                             lw.en.eq(s2_v & ~s2_e & s2_a)]

        # ------------------------------------------------------------------ flip counting / mode history
        imm = Signal(init=1)              # mode chosen at step start (no deferral)
        neg_f = Signal()                  # process unflipped spins after a global sign flip
        decided = Signal(init=1)
        flipr = Signal(P, reset_less=True)
        fpv = Signal(); fpl = Signal()
        m.d.sync += [flipr.eq(flipv), fpv.eq(s2_v & ~s2_e), fpl.eq(s2_v & ~s2_e & (s2_k == Cn - 1))]
        pc = Signal(range(P + 1))
        m.d.comb += pc.eq(tree_sum([flipr[i] for i in range(P)]))
        fc = Signal(range(N + 1)); fc1 = Signal(range(N + 1)); fc2 = Signal(range(N + 1))
        ftot = Signal(range(2 * N + 1))
        m.d.comb += ftot.eq(fc + pc)
        fc_clr = Signal()
        with m.If(fc_clr):
            m.d.sync += [fc.eq(0), fc1.eq(0), fc2.eq(0)]
        with m.Elif(fpv & fpl):
            m.d.sync += [fc.eq(0), fc1.eq(ftot), fc2.eq(fc1)]
        with m.Elif(fpv):
            m.d.sync += fc.eq(ftot)

        # ------------------------------------------------------------------ flip table (per chunk)
        def lowest(v, nb, sgn=None):
            lo_ = Signal(len(v))
            m.d.comb += lo_.eq(v & (~v + 1))
            r = Signal(nb)
            for t in range(nb):
                m.d.comb += r[t].eq(Cat(*([lo_[k] for k in range(len(v)) if (k >> t) & 1] + [Const(0, 1)])).any())
            if sgn is None:
                return r
            sb = Signal()
            m.d.comb += sb.eq((lo_ & sgn).any())
[10 tool calls and 75 minutes left]
```

</details>

### Tool call 21

```bash
cd /work && sed -n 250,520p elab.py
```

<details>
<summary>Output (250 lines, click to open)</summary>

```text
            m.d.comb += sb.eq((lo_ & sgn).any())
            return r, sb
        tA = Array([Signal(P, name=f"tA{k}") for k in range(NCH)])
        tB = Array([Signal(P, name=f"tB{k}") for k in range(NCH)])
        tS = Array([Signal(P, name=f"tS{k}") for k in range(NCH)])
        tAi = Array([Signal(LB, name=f"tAi{k}") for k in range(NCH)])
        tBi = Array([Signal(LB, name=f"tBi{k}") for k in range(NCH)])
        tAm = Array([Signal(name=f"tAm{k}") for k in range(NCH)])
        tBm = Array([Signal(name=f"tBm{k}") for k in range(NCH)])
        tv = Signal(NCH); nzA = Signal(NCH); nzB = Signal(NCH)
        cur_v = Signal(); cur_k = Signal(KB); cur_mask = Signal(P); cur_sgn = Signal(P)
        nx_idx = Signal(LB); nx_m = Signal()
        wr_v = Signal()
        m.d.comb += wr_v.eq(s2_v & ~s2_e)
        effp = Signal(P)
        m.d.comb += effp.eq(Mux(neg_f, mBv, flipv))
        lowA, mA_at = lowest(flipv, LB, push_sgn)
        lowB, mB_at = lowest(mBv, LB, push_sgn)
        pend = Signal(NCH)
        m.d.comb += pend.eq(tv & Mux(neg_f, nzB, nzA) & decided.replicate(NCH))
        pidx = lowest(pend, KB)
        any_pend = Signal()
        m.d.comb += any_pend.eq(pend != 0)

        oh_n = Signal(P)
        m.d.comb += oh_n.eq(Const(1, P) << nx_idx)
        rest = Signal(P)
        m.d.comb += rest.eq(cur_mask & ~oh_n)
        lr, lrm = lowest(rest, LB, cur_sgn)
        pick_en = Signal()
        do_pick = Signal()
        m.d.comb += do_pick.eq(cur_v & pick_en)
        need_load = Signal()
        m.d.comb += need_load.eq(~cur_v | (do_pick & (rest == 0)))
        load_tab = Signal(); bypass = Signal()
        m.d.comb += [load_tab.eq(need_load & any_pend),
                     bypass.eq(need_load & ~any_pend & wr_v & decided & imm & (effp != 0))]
        with m.If(need_load):
            with m.If(any_pend):
                m.d.sync += [cur_v.eq(1), cur_k.eq(pidx),
                             cur_mask.eq(Mux(neg_f, tB[pidx], tA[pidx])), cur_sgn.eq(tS[pidx]),
                             nx_idx.eq(Mux(neg_f, tBi[pidx], tAi[pidx])),
                             nx_m.eq(Mux(neg_f, tBm[pidx], tAm[pidx]))]
            with m.Elif(bypass):
                m.d.sync += [cur_v.eq(1), cur_k.eq(s2_k), cur_mask.eq(effp), cur_sgn.eq(push_sgn),
                             nx_idx.eq(Mux(neg_f, lowB, lowA)), nx_m.eq(Mux(neg_f, mB_at, mA_at))]
            with m.Else():
                m.d.sync += cur_v.eq(0)
        with m.Elif(do_pick):
            m.d.sync += [cur_mask.eq(rest), nx_idx.eq(lr), nx_m.eq(lrm)]
        with m.If(wr_v):
            m.d.sync += [tA[s2_k].eq(flipv), tB[s2_k].eq(mBv), tS[s2_k].eq(push_sgn),
                         tAi[s2_k].eq(lowA), tBi[s2_k].eq(lowB), tAm[s2_k].eq(mA_at), tBm[s2_k].eq(mB_at)]
        for k in range(NCH):
            with m.If(wr_v & (s2_k == k)):
                m.d.sync += [nzA[k].eq(flipv != 0), nzB[k].eq(mBv != 0), tv[k].eq(~bypass)]
            with m.Elif(load_tab & (pidx == k)):
                m.d.sync += tv[k].eq(0)

        fsm_pk_v = Signal(); fsm_pk_j = Signal(JB); fsm_pk_m = Signal()
        m.d.comb += [
            pk_v.eq(fsm_pk_v | do_pick),
            pk_j.eq(Mux(do_pick, Cat(cur_k, nx_idx), fsm_pk_j)),
            pk_m.eq(Mux(do_pick, nx_m, fsm_pk_m)),
            pk_1x.eq(~do_pick),
        ]

        # ------------------------------------------------------------------ scalar setup (serial multiplier)
        mul_a = Signal(signed(48)); mul_b = Signal(32); mul_acc = Signal(signed(80))
        mul_cnt = Signal(5); mul_idx = Signal(3)
        K1 = Signal(signed(32)); K = Signal(signed(48)); m10 = Signal(signed(64)); dm = Signal(signed(80))
        m1acc = Signal(signed(96))
        M1_next = Signal(signed(MW)); M1_0 = Signal(signed(MW))
        m.d.sync += [M1_next.eq(sat((m1acc - dm) >> 43, MW)), M1_0.eq(sat(m1acc >> 43, MW))]
        addend = Mux(mul_b[31], Mux(mul_cnt == 0, -mul_a, mul_a), 0)

        # PRNG
        prng = Signal(32)
        r1 = prng ^ (prng << 13)[0:32]
        r2 = r1 ^ (r1 >> 17)
        r3 = r2 ^ (r2 << 5)[0:32]
        def small(v12):
            w = v12.as_signed()
            return w - (w >> 2) + (w >> 4) - (w >> 6)
        x0 = Signal(signed(16)); y0 = Signal(signed(16))
        m.d.comb += [x0.eq(small(prng[0:12])), y0.eq(small(prng[16:28]))]

        # ------------------------------------------------------------------ FSM
        (S_IDLE, S_SETUP, S_MUL, S_MULST, S_ICLR, S_ISP, S_IWAIT, S_STEP,
         S_FE, S_FEW, S_FSUM, S_FCMP) = range(12)
        state = Signal(4)
        cnt = Signal(range(P + 2))
        jcnt = Signal(range(N + 1))
        iss_cnt = Signal(range(NCH + 1))
        sc = Signal(16)
        rs = Signal(8)
        first = Signal()
        E2 = Signal(signed(40))
        bestE = Signal(signed(40))
        best_sp = Signal(N)
        busy = Signal(); done = Signal(); cyc = Signal(32)
        m.d.comb += [self.busy.eq(busy), self.done.eq(done), self.cycles.eq(cyc),
                     self.spins.eq(best_sp), self.best_energy.eq(bestE[0:32])]
        with m.If(busy):
            m.d.sync += cyc.eq(cyc + 1)

        m.d.sync += iw_v.eq(0)
        step_done = Signal()
        last = Signal()
        early = Signal()
        m.d.comb += [
            early.eq(wr_v & (s2_k == Cn - 1) & imm & decided & (effp == 0) & (Cn > 1)),
            step_done.eq((iss_cnt == Cn) & ~s0_v & ~s1_v & (~s2_v | early) & ~any_pend & ~cur_v
                         & ~f1_v & decided),
            last.eq((sc + 1) >= self.n_steps),
        ]
        neg_ok = (Cn == NCH) if NCH >= 4 else Const(0, 1)
        lo1 = (fc1 << 2) < n_eff
        lo2 = (fc2 << 2) < n_eff
        hi1 = (fc1 << 2) > (n_eff + (n_eff << 1))
        hi2 = (fc2 << 2) > (n_eff + (n_eff << 1))

        with m.Switch(state):
            with m.Case(S_SETUP):
                with m.Switch(mul_idx):
                    with m.Case(0):
                        m.d.sync += [mul_a.eq(self.delta), mul_b.eq(self.dt)]
                    with m.Case(1):
                        m.d.sync += [mul_a.eq(K1), mul_b.eq(self.dt)]
                    with m.Case(2):
                        m.d.sync += [mul_a.eq(K), mul_b.eq(self.c0)]
                    with m.Case(3):
                        m.d.sync += [mul_a.eq(K), mul_b.eq(self.delta)]
                    with m.Default():
                        m.d.sync += [mul_a.eq(K), mul_b.eq(self.a_step)]
                m.d.sync += [mul_acc.eq(0), mul_cnt.eq(0), state.eq(S_MUL)]
            with m.Case(S_MUL):
                m.d.sync += [mul_acc.eq((mul_acc << 1) + addend), mul_b.eq(mul_b << 1),
                             mul_cnt.eq(mul_cnt + 1)]
                with m.If(mul_cnt == 31):
                    m.d.sync += state.eq(S_MULST)
            with m.Case(S_MULST):
                with m.Switch(mul_idx):
                    with m.Case(0):
                        m.d.sync += [K1.eq(mul_acc[0:32]), K1_18.eq(mul_acc[14:32])]
                    with m.Case(1):
                        m.d.sync += K.eq(mul_acc[0:48])
                    with m.Case(2):
                        m.d.sync += [x.eq(sat(mul_acc >> 25, MW)) for x in M2g]
                    with m.Case(3):
                        m.d.sync += m10.eq(mul_acc[0:64])
                    with m.Default():
                        m.d.sync += dm.eq(mul_acc)
                m.d.sync += mul_idx.eq(mul_idx + 1)
                with m.If(mul_idx == 4):
                    m.d.sync += state.eq(S_ICLR)
                with m.Else():
                    m.d.sync += state.eq(S_SETUP)
            with m.Case(S_ICLR):
                m.d.comb += [f_clear.eq(1), eclr.eq(1)]
                m.d.sync += [m1acc.eq(m10 << 16), jcnt.eq(0), cnt.eq(0), sig.eq(0)]
                with m.If(n_eff == 0):
                    m.d.sync += state.eq(S_IWAIT)
                with m.Else():
                    m.d.sync += state.eq(S_ISP)
            with m.Case(S_ISP):
                m.d.comb += [fsm_pk_v.eq(1), fsm_pk_j.eq(jcnt), fsm_pk_m.eq(x0[-1])]
                m.d.sync += [prng.eq(r3), iw_v.eq(1), iw_j.eq(jcnt), iw_x.eq(x0 << (XF - 14)),
                             iw_y.eq(y0), jcnt.eq(jcnt + 1)]
                with m.If(jcnt == n_eff - 1):
                    m.d.sync += [state.eq(S_IWAIT), cnt.eq(0)]
            with m.Case(S_IWAIT):
                m.d.comb += fc_clr.eq(1)
                m.d.sync += [cnt.eq(cnt + 1), imm.eq(1), neg_f.eq(0), decided.eq(1)]
                with m.If(cnt == 1):
                    m.d.sync += [iss_cnt.eq(0), sc.eq(0)]
                    m.d.sync += [x.eq(M1_0) for x in M1g]
                    with m.If(self.n_steps == 0):
                        m.d.sync += state.eq(S_FE)
                    with m.Else():
                        m.d.sync += state.eq(S_STEP)
            with m.Case(S_STEP):
                m.d.comb += [
                    pick_en.eq(imm | decided),
                    iss_v.eq((iss_cnt < Cn) | (step_done & ~last & (Cn != 0))),
                ]
                with m.If(iss_cnt == 2):
                    with m.If(~neg_ok | (lo1 & lo2)):
                        m.d.sync += [imm.eq(1), neg_f.eq(0), decided.eq(1)]
                    with m.Elif(hi1 & hi2):
                        m.d.sync += [imm.eq(1), neg_f.eq(1), decided.eq(1), sig.eq(~sig)]
                    with m.Else():
                        m.d.sync += [imm.eq(0), neg_f.eq(0), decided.eq(0)]
                with m.If(~imm & ~decided & fpv & fpl):
                    m.d.sync += decided.eq(1)
                    with m.If((ftot << 1) > n_eff):
                        m.d.sync += [neg_f.eq(1), sig.eq(~sig)]
                with m.If(step_done):
                    m.d.sync += iss_cnt.eq(1)
                    m.d.sync += [x.eq(M1_next) for x in M1g]
                    with m.If(last):
                        m.d.sync += [state.eq(S_FE), iss_cnt.eq(0)]
                with m.Elif(iss_cnt < Cn):
                    m.d.sync += iss_cnt.eq(iss_cnt + 1)
            with m.Case(S_FE):
                m.d.comb += [iss_v.eq(1), iss_e.eq(1)]
                m.d.sync += [iss_cnt.eq(iss_cnt + 1), E2.eq(0)]
                with m.If(iss_cnt == Cn - 1):
                    m.d.sync += [state.eq(S_FEW), cnt.eq(0)]
            with m.Case(S_FEW):
                m.d.sync += cnt.eq(cnt + 1)
                with m.If(cnt == 2):
                    m.d.sync += [state.eq(S_FSUM), cnt.eq(0)]
            with m.Case(S_FSUM):
                m.d.comb += eshift.eq(1)
                m.d.sync += [E2.eq(E2 + eacc[0]), cnt.eq(cnt + 1)]
                with m.If(cnt == P - 1):
                    m.d.sync += state.eq(S_FCMP)
            with m.Case(S_FCMP):
                Ecur = -(E2 >> 1)
                with m.If(first | (Ecur < bestE)):
                    m.d.sync += [bestE.eq(Ecur), best_sp.eq(sp_cur), first.eq(0)]
                m.d.sync += rs.eq(rs + 1)
                with m.If((rs + 1) >= Mux(self.n_restarts == 0, 1, self.n_restarts)):
                    m.d.sync += [state.eq(S_IDLE), busy.eq(0), done.eq(1)]
                with m.Else():
                    m.d.sync += state.eq(S_ICLR)

        with m.If(iss_v):
            m.d.sync += [x.eq(Mux(x == Cn - 1, 0, x + 1)) for x in [kreg] + kg]
            m.d.sync += [x.eq(kreg != Cn - 1) for x in frz_c]
        with m.If(~frz_c[0]):
            m.d.sync += sig_r.eq(sig)
        step_done_r = Signal()
        m.d.sync += step_done_r.eq(step_done & (state == S_STEP))
        with m.If(step_done_r):
            m.d.sync += [tv.eq(0), sc.eq(sc + 1), m1acc.eq(m1acc - dm)]

        with m.If(self.start):
            m.d.sync += [
                kreg.eq(0), sig.eq(0), tv.eq(0), *[x.eq(0) for x in frz_c],
                *[x.eq(0) for x in kg],
                state.eq(S_SETUP), mul_idx.eq(0), busy.eq(1), done.eq(0), cyc.eq(0),
                prng.eq(Mux(self.seed == 0, 0x2545F491, self.seed)),
                actv.eq(Cat(*[n_eff > i for i in range(N)])),
                Cn.eq(Mux(n_eff >= NCH, NCH, n_eff)),
                rs.eq(0), first.eq(1), bestE.eq(0), best_sp.eq(0), cur_v.eq(0),
            ]
        return m
[9 tool calls and 75 minutes left]
```

</details>

## Final answer

Attempt 2's design placed, routed and ran on the board: feasible allocation, 22 bids, 90.2% of optimal revenue, 1,285,868 cycles. This version makes each step cheaper and keeps that floorplan. Every change reproduces the reference model's results exactly in simulation, so the returned spins should be the same as before.

**What changed:**

- **Better choice of rows to replay when most spins flip.** When more than half the spins flip in a step, it is cheaper to negate all coupling sums at once and replay only the spins that did not flip. Attempt 2 chose between the two from the previous step's flip count. That choice is wrong every time when big and small flip counts alternate from step to step, and my test instances showed exactly that. Now the core:
  - commits early when the last two steps were both clearly low (or clearly high);
  - otherwise waits until all chunks have reported and picks the cheaper option for this step.
  - The flip queue is now indexed by chunk and stores both masks so either choice can be served.
- **Shorter tail on each step:**
  - A step ends one cycle earlier when its last chunk produced no flips.
  - The next row index is computed one cycle ahead, which removes the address register stage while still driving the BRAM address straight from flip-flops.
  - A frozen copy of the coupling sums (6.4K extra flip-flops) lets row updates start while chunks are still being read.

**Cycle counts in my simulations (attempt 2 → this version):**

| Case | Before | After |
|---|---|---|
| Low flips, 400 steps | 6,458 | 6,000 |
| Low flips, 60 steps × 2 restarts | 2,407 | 2,280 |
| Alternating flip counts, 40 steps | 3,425 (v2-equivalent logic) | 3,366 |
| Nearly every spin flips every step | 2,173 | 1,911 |

The minimum step is now 10 cycles (8 chunks + 2). I tried issuing the chunks most likely to flip first, but it saved nothing in simulation, so it is not included.

Yosys (no nextpnr in my sandbox) reports 21.6K LUT4, 27K FF, 128 DP16KD and 129 MULT18X18D.

**Timing risk:** the early-finish check runs from the lane registers through a 32-input reduction to the step controller. I estimate it at 16–18 ns against the 20 ns clock, close to a similar path in attempt 2. That attempt built successfully but no timing figures were reported, so this is the most likely place to fail at 50 MHz.

```python
    def elaborate(self, platform):
        m = Module()
        from amaranth.hdl import Const, unsigned, Array

        N = N_SPINS
        P = 32 if N >= 32 else N          # lanes; lane l owns spins l*NCH .. l*NCH+NCH-1
        NCH = N // P                      # spins per lane = chunks per sweep
        KB = max(1, (NCH - 1).bit_length())
        LB = max(1, (P - 1).bit_length())
        JB = max(1, (N - 1).bit_length())
        W = FXP_W
        LW = NCH * W                      # per-lane J word (NCH columns)
        DEPTH = 2 * N                     # rows 0..N-1 = J, last row stays zero
        AB = (DEPTH - 1).bit_length()
        ZROW = DEPTH - 1
        FW = 25                           # coupling-sum accumulator, Q10.14
        XF = 24                           # x / u fractional bits
        XW = XF + 3
        UW = XF + 4
        MW = 35                           # M1/M2 Q6.29
        ONE = 1 << XF
        NG = 4 if P >= 4 else 1           # replicated scalar groups
        GL = P // NG

        def sat(v, width):
            vw = len(v)
            if vw <= width:
                return v
            hi = v[width - 1:]
            ok = (hi == 0) | (hi == (1 << (vw - width + 1)) - 1)
            return Mux(ok, v[0:width],
                       Mux(v[-1], Const(1 << (width - 1), width), Const((1 << (width - 1)) - 1, width)))

        def tree_sum(vals):
            vals = list(vals)
            while len(vals) > 1:
                nv = [vals[a] + vals[a + 1] for a in range(0, len(vals) - 1, 2)]
                if len(vals) % 2:
                    nv.append(vals[-1])
                vals = nv
            return vals[0]

        # ------------------------------------------------------------------ load port (registered)
        ld_en = Signal(); ld_idx = Signal(17); ld_dat = Signal(W); ld_tgt = Signal()
        m.d.sync += [ld_en.eq(self.ld_en), ld_idx.eq(self.ld_index), ld_dat.eq(self.ld_data),
                     ld_tgt.eq(self.ld_target)]
        col = ld_idx[0:JB]
        row = ld_idx[JB:2 * JB]
        slot = col[0:KB]
        lane = col[KB:JB]
        jwe = Signal(); hwe = Signal()
        m.d.comb += [jwe.eq(ld_en & ~ld_tgt & (ld_idx < J_COUNT)),
                     hwe.eq(ld_en & ld_tgt & (ld_idx < H_COUNT))]
        oh = Signal(NCH)
        m.d.comb += oh.eq(Const(1, NCH) << slot)

        # ------------------------------------------------------------------ pick / row-read pipeline
        pk_v = Signal(); pk_j = Signal(JB); pk_m = Signal(); pk_1x = Signal()
        sig = Signal()                    # global sign of stored coupling sums
        rd_addr = Signal(AB)
        m.d.comb += rd_addr.eq(Mux(pk_v, pk_j, ZROW))
        f1_v = Signal()
        f1_mc = [Signal(init=q, name=f"f1_m{q}") for q in range(2)]
        f1_xc = [Signal(init=q, name=f"f1_1x{q}") for q in range(2)]
        m.d.sync += f1_v.eq(pk_v)
        m.d.sync += [x.eq((pk_m ^ sig) & pk_v) for x in f1_mc] + [x.eq(pk_1x) for x in f1_xc]
        f_clear = Signal()
        f_clr_c = [Signal(init=q, name=f"f_clr{q}") for q in range(2)]
        m.d.sync += [x.eq(f_clear) for x in f_clr_c]
        # snapshot freeze: coupling sums read by the update lanes are frozen while a sweep is issued
        frz_c = [Signal(init=q, name=f"frz{q}") for q in range(2)]
        sig_r = Signal()

        # ------------------------------------------------------------------ control / shared regs
        actv = Signal(N)
        Cn = Signal(range(NCH + 1))
        n_eff = Signal(range(N + 1))
        m.d.comb += n_eff.eq(Mux(self.n_spins > N, N, self.n_spins))

        iss_v = Signal(); iss_e = Signal()
        kreg = Signal(KB)
        kg = [Signal(KB, init=(g + 1) % (1 << KB), name=f"kg{g}") for g in range(NG)]
        s0_v = Signal(); s0_k = Signal(KB); s0_e = Signal()
        s1_v = Signal(); s1_k = Signal(KB); s1_e = Signal()
        s2_v = Signal(); s2_k = Signal(KB); s2_e = Signal()
        m.d.sync += [s0_v.eq(iss_v), s0_k.eq(kreg), s0_e.eq(iss_e),
                     s1_v.eq(s0_v), s1_k.eq(s0_k), s1_e.eq(s0_e),
                     s2_v.eq(s1_v), s2_k.eq(s1_k), s2_e.eq(s1_e)]
        M1g = [Signal(signed(MW), init=g + 1, name=f"M1g{g}") for g in range(NG)]
        M2g = [Signal(signed(MW), init=g + 1, name=f"M2g{g}") for g in range(NG)]

        iw_v = Signal(); iw_j = Signal(JB); iw_x = Signal(signed(XW)); iw_y = Signal(signed(16))
        K1_18 = Signal(signed(18))
        iw_u = Signal(signed(UW))
        m.d.comb += iw_u.eq((K1_18 * iw_y) >> 4)

        mBv = Signal(P); push_sgn = Signal(P); flipv = Signal(P)
        sp_cur = Signal(N)
        eclr = Signal(); eshift = Signal()
        eacc = [Signal(signed(29), name=f"eacc{l}") for l in range(P)]

        for l in range(P):
            g = l // GL
            hq = (2 * l) // P
            f1_m = f1_mc[hq]; f1_1x = f1_xc[hq]; f_clear_r = f_clr_c[hq]; frz = frz_c[hq]
            kl = kg[g]
            # J columns l*NCH.. of every row, plus h slice and x/u state
            jm = Memory(shape=unsigned(LW), depth=DEPTH, init=[])
            m.submodules[f"jm{l}"] = jm
            jw = jm.write_port(granularity=W)
            jr = jm.read_port()
            m.d.comb += [jw.addr.eq(row), jw.data.eq(ld_dat.replicate(NCH)),
                         jw.en.eq(Mux(jwe & (lane == l), oh, 0)), jr.addr.eq(rd_addr)]
            hm = Memory(shape=unsigned(W), depth=NCH, init=[])
            m.submodules[f"hm{l}"] = hm
            hw = hm.write_port()
            hr = hm.read_port(domain="comb")
            m.d.comb += [hw.addr.eq(slot), hw.data.eq(ld_dat), hw.en.eq(hwe & (lane == l)),
                         hr.addr.eq(kl)]
            lm = Memory(shape=unsigned(XW + UW), depth=NCH, init=[])
            m.submodules[f"lm{l}"] = lm
            lr = lm.read_port(domain="comb")
            lw = lm.write_port()
            m.d.comb += lr.addr.eq(kl)

            # coupling-sum accumulators (local to this lane)
            Gl = []
            for c in range(NCH):
                Gi = Signal(signed(FW), name=f"G{l}_{c}", reset_less=True)
                Gs = Signal(signed(FW), name=f"Gs{l}_{c}", reset_less=True)
                Gn = Signal(signed(FW), name=f"Gn{l}_{c}")
                jv = jr.data[c * W:(c + 1) * W].as_signed()
                op = Signal(signed(FW), name=f"op{l}_{c}")
                m.d.comb += op.eq(Mux(f1_1x, jv, jv << 1))
                opx = Signal(FW, name=f"opx{l}_{c}")
                m.d.comb += opx.eq(op.as_unsigned() ^ f1_m.replicate(FW))
                ssum = Cat(Const(1, 1), Gi.as_unsigned()) + Cat(f1_m, opx)
                m.d.comb += Gn.eq(ssum[1:FW + 1])
                with m.If(f_clear_r):
                    m.d.sync += Gi.eq(0)
                with m.Else():
                    m.d.sync += Gi.eq(Gn)
                with m.If(f_clear_r):
                    m.d.sync += Gs.eq(0)
                with m.Elif(~frz):
                    m.d.sync += Gs.eq(Gn)
                Gl.append(Gs)

            # S0 : select spin, F = h + sig*G
            gsel = Signal(signed(FW), name=f"gsel{l}")
            m.d.comb += gsel.eq(Array(Gl)[kl])
            hx = Signal(signed(FW), name=f"hx{l}")
            m.d.comb += hx.eq(hr.data.as_signed())
            gx = Signal(FW, name=f"gx{l}")
            m.d.comb += gx.eq(gsel.as_unsigned() ^ sig_r.replicate(FW))
            fsum = Signal(signed(FW), name=f"fsum{l}")
            m.d.comb += fsum.eq((Cat(Const(1, 1), hx.as_unsigned()) + Cat(sig_r, gx))[1:FW + 1])
            asel = Array([actv[l * NCH + k] for k in range(NCH)])[kl]
            s0_F = Signal(signed(FW), name=f"s0_F{l}", reset_less=True)
            s0_F18 = Signal(signed(18), name=f"s0_F18_{l}", reset_less=True)
            s0_h = Signal(signed(W), name=f"s0_h{l}", reset_less=True)
            s0_x = Signal(signed(XW), name=f"s0_x{l}", reset_less=True)
            s0_u = Signal(signed(UW), name=f"s0_u{l}", reset_less=True)
            s0_a = Signal(name=f"s0_a{l}", reset_less=True)
            m.d.sync += [s0_F.eq(fsum), s0_F18.eq(sat(fsum >> 3, 18)), s0_h.eq(hr.data),
                         s0_x.eq(lr.data[0:XW]), s0_u.eq(lr.data[XW:XW + UW]), s0_a.eq(asel)]
            for k in range(NCH):
                with m.If(s0_v & s0_e & (s0_k == k)):
                    m.d.sync += sp_cur[l * NCH + k].eq(~s0_x[-1] & s0_a)

            # energy accumulator (local), reduced by a neighbour chain
            ev = Signal(signed(29), name=f"ev{l}")
            m.d.comb += ev.eq(s0_F + s0_h)
            eneg = s0_x[-1]
            evx = Signal(29, name=f"evx{l}")
            m.d.comb += evx.eq(ev.as_unsigned() ^ eneg.replicate(29))
            esum = (Cat(Const(1, 1), eacc[l].as_unsigned()) + Cat(eneg, evx))[1:30]
            with m.If(eclr):
                m.d.sync += eacc[l].eq(0)
            with m.Elif(eshift):
                m.d.sync += eacc[l].eq(eacc[l + 1] if l + 1 < P else 0)
            with m.Elif(s0_v & s0_e & s0_a):
                m.d.sync += eacc[l].eq(esum)

            # S1 : multipliers
            s1_p1 = Signal(signed(MW + 18), name=f"s1_p1_{l}", reset_less=True)
            s1_p2 = Signal(signed(MW + 18), name=f"s1_p2_{l}", reset_less=True)
            s1_xu = Signal(signed(XW + 2), name=f"s1_xu{l}", reset_less=True)
            s1_u = Signal(signed(UW), name=f"s1_u{l}", reset_less=True)
            s1_xs = Signal(name=f"s1_xs{l}", reset_less=True)
            s1_a = Signal(name=f"s1_a{l}", reset_less=True)
            xq = s0_x[XF - 16:XF + 2].as_signed()
            m.d.sync += [s1_p1.eq(M1g[g] * xq), s1_p2.eq(M2g[g] * s0_F18),
                         s1_xu.eq(s0_x + s0_u), s1_u.eq(s0_u), s1_xs.eq(s0_x[-1]), s1_a.eq(s0_a)]
            # S2 : momentum / position
            d = (s1_p2 >> 16) - (s1_p1 >> 21)
            s2_un = Signal(signed(40), name=f"s2_un{l}", reset_less=True)
            s2_xn = Signal(signed(40), name=f"s2_xn{l}", reset_less=True)
            s2_xs = Signal(name=f"s2_xs{l}", reset_less=True)
            s2_a = Signal(name=f"s2_a{l}", reset_less=True)
            m.d.sync += [s2_un.eq(s1_u + d), s2_xn.eq(s1_xu + d), s2_xs.eq(s1_xs), s2_a.eq(s1_a)]
            # S3 : wall, write-back, flip detect
            top = s2_xn[XF:40]
            neg = s2_xn[39]
            lo = Signal(name=f"lo{l}"); hi = Signal(name=f"hi{l}")
            m.d.comb += [lo.eq(neg & ~(top == (1 << (40 - XF)) - 1)),
                         hi.eq(~neg & ~((top == 0) | ((top == 1) & (s2_xn[0:XF] == 0))))]
            x_out = Signal(signed(XW), name=f"x_out{l}")
            u_out = Signal(signed(UW), name=f"u_out{l}")
            m.d.comb += [x_out.eq(Mux(hi, ONE, Mux(lo, -ONE, s2_xn))),
                         u_out.eq(Mux(hi | lo, 0, s2_un))]
            chg = neg ^ s2_xs
            m.d.comb += [flipv[l].eq(s2_a & chg), mBv[l].eq(s2_a & ~chg), push_sgn[l].eq(neg)]
            with m.If(iw_v & (iw_j[KB:JB] == l)):
                m.d.comb += [lw.addr.eq(iw_j[0:KB]), lw.data.eq(Cat(iw_x, iw_u)), lw.en.eq(1)]
            with m.Else():
                m.d.comb += [lw.addr.eq(s2_k), lw.data.eq(Cat(x_out, u_out)),
                             lw.en.eq(s2_v & ~s2_e & s2_a)]

        # ------------------------------------------------------------------ flip counting / mode history
        imm = Signal(init=1)              # mode chosen at step start (no deferral)
        neg_f = Signal()                  # process unflipped spins after a global sign flip
        decided = Signal(init=1)
        flipr = Signal(P, reset_less=True)
        fpv = Signal(); fpl = Signal()
        m.d.sync += [flipr.eq(flipv), fpv.eq(s2_v & ~s2_e), fpl.eq(s2_v & ~s2_e & (s2_k == Cn - 1))]
        pc = Signal(range(P + 1))
        m.d.comb += pc.eq(tree_sum([flipr[i] for i in range(P)]))
        fc = Signal(range(N + 1)); fc1 = Signal(range(N + 1)); fc2 = Signal(range(N + 1))
        ftot = Signal(range(2 * N + 1))
        m.d.comb += ftot.eq(fc + pc)
        fc_clr = Signal()
        with m.If(fc_clr):
            m.d.sync += [fc.eq(0), fc1.eq(0), fc2.eq(0)]
        with m.Elif(fpv & fpl):
            m.d.sync += [fc.eq(0), fc1.eq(ftot), fc2.eq(fc1)]
        with m.Elif(fpv):
            m.d.sync += fc.eq(ftot)

        # ------------------------------------------------------------------ flip table (per chunk)
        def lowest(v, nb, sgn=None):
            lo_ = Signal(len(v))
            m.d.comb += lo_.eq(v & (~v + 1))
            r = Signal(nb)
            for t in range(nb):
                m.d.comb += r[t].eq(Cat(*([lo_[k] for k in range(len(v)) if (k >> t) & 1] + [Const(0, 1)])).any())
            if sgn is None:
                return r
            sb = Signal()
            m.d.comb += sb.eq((lo_ & sgn).any())
            return r, sb
        tA = Array([Signal(P, name=f"tA{k}") for k in range(NCH)])
        tB = Array([Signal(P, name=f"tB{k}") for k in range(NCH)])
        tS = Array([Signal(P, name=f"tS{k}") for k in range(NCH)])
        tAi = Array([Signal(LB, name=f"tAi{k}") for k in range(NCH)])
        tBi = Array([Signal(LB, name=f"tBi{k}") for k in range(NCH)])
        tAm = Array([Signal(name=f"tAm{k}") for k in range(NCH)])
        tBm = Array([Signal(name=f"tBm{k}") for k in range(NCH)])
        tv = Signal(NCH); nzA = Signal(NCH); nzB = Signal(NCH)
        cur_v = Signal(); cur_k = Signal(KB); cur_mask = Signal(P); cur_sgn = Signal(P)
        nx_idx = Signal(LB); nx_m = Signal()
        wr_v = Signal()
        m.d.comb += wr_v.eq(s2_v & ~s2_e)
        effp = Signal(P)
        m.d.comb += effp.eq(Mux(neg_f, mBv, flipv))
        lowA, mA_at = lowest(flipv, LB, push_sgn)
        lowB, mB_at = lowest(mBv, LB, push_sgn)
        pend = Signal(NCH)
        m.d.comb += pend.eq(tv & Mux(neg_f, nzB, nzA) & decided.replicate(NCH))
        pidx = lowest(pend, KB)
        any_pend = Signal()
        m.d.comb += any_pend.eq(pend != 0)

        oh_n = Signal(P)
        m.d.comb += oh_n.eq(Const(1, P) << nx_idx)
        rest = Signal(P)
        m.d.comb += rest.eq(cur_mask & ~oh_n)
        lr, lrm = lowest(rest, LB, cur_sgn)
        pick_en = Signal()
        do_pick = Signal()
        m.d.comb += do_pick.eq(cur_v & pick_en)
        need_load = Signal()
        m.d.comb += need_load.eq(~cur_v | (do_pick & (rest == 0)))
        load_tab = Signal(); bypass = Signal()
        m.d.comb += [load_tab.eq(need_load & any_pend),
                     bypass.eq(need_load & ~any_pend & wr_v & decided & imm & (effp != 0))]
        with m.If(need_load):
            with m.If(any_pend):
                m.d.sync += [cur_v.eq(1), cur_k.eq(pidx),
                             cur_mask.eq(Mux(neg_f, tB[pidx], tA[pidx])), cur_sgn.eq(tS[pidx]),
                             nx_idx.eq(Mux(neg_f, tBi[pidx], tAi[pidx])),
                             nx_m.eq(Mux(neg_f, tBm[pidx], tAm[pidx]))]
            with m.Elif(bypass):
                m.d.sync += [cur_v.eq(1), cur_k.eq(s2_k), cur_mask.eq(effp), cur_sgn.eq(push_sgn),
                             nx_idx.eq(Mux(neg_f, lowB, lowA)), nx_m.eq(Mux(neg_f, mB_at, mA_at))]
            with m.Else():
                m.d.sync += cur_v.eq(0)
        with m.Elif(do_pick):
            m.d.sync += [cur_mask.eq(rest), nx_idx.eq(lr), nx_m.eq(lrm)]
        with m.If(wr_v):
            m.d.sync += [tA[s2_k].eq(flipv), tB[s2_k].eq(mBv), tS[s2_k].eq(push_sgn),
                         tAi[s2_k].eq(lowA), tBi[s2_k].eq(lowB), tAm[s2_k].eq(mA_at), tBm[s2_k].eq(mB_at)]
        for k in range(NCH):
            with m.If(wr_v & (s2_k == k)):
                m.d.sync += [nzA[k].eq(flipv != 0), nzB[k].eq(mBv != 0), tv[k].eq(~bypass)]
            with m.Elif(load_tab & (pidx == k)):
                m.d.sync += tv[k].eq(0)

        fsm_pk_v = Signal(); fsm_pk_j = Signal(JB); fsm_pk_m = Signal()
        m.d.comb += [
            pk_v.eq(fsm_pk_v | do_pick),
            pk_j.eq(Mux(do_pick, Cat(cur_k, nx_idx), fsm_pk_j)),
            pk_m.eq(Mux(do_pick, nx_m, fsm_pk_m)),
            pk_1x.eq(~do_pick),
        ]

        # ------------------------------------------------------------------ scalar setup (serial multiplier)
        mul_a = Signal(signed(48)); mul_b = Signal(32); mul_acc = Signal(signed(80))
        mul_cnt = Signal(5); mul_idx = Signal(3)
        K1 = Signal(signed(32)); K = Signal(signed(48)); m10 = Signal(signed(64)); dm = Signal(signed(80))
        m1acc = Signal(signed(96))
        M1_next = Signal(signed(MW)); M1_0 = Signal(signed(MW))
        m.d.sync += [M1_next.eq(sat((m1acc - dm) >> 43, MW)), M1_0.eq(sat(m1acc >> 43, MW))]
        addend = Mux(mul_b[31], Mux(mul_cnt == 0, -mul_a, mul_a), 0)

        # PRNG
        prng = Signal(32)
        r1 = prng ^ (prng << 13)[0:32]
        r2 = r1 ^ (r1 >> 17)
        r3 = r2 ^ (r2 << 5)[0:32]
        def small(v12):
            w = v12.as_signed()
            return w - (w >> 2) + (w >> 4) - (w >> 6)
        x0 = Signal(signed(16)); y0 = Signal(signed(16))
        m.d.comb += [x0.eq(small(prng[0:12])), y0.eq(small(prng[16:28]))]

        # ------------------------------------------------------------------ FSM
        (S_IDLE, S_SETUP, S_MUL, S_MULST, S_ICLR, S_ISP, S_IWAIT, S_STEP,
         S_FE, S_FEW, S_FSUM, S_FCMP) = range(12)
        state = Signal(4)
        cnt = Signal(range(P + 2))
        jcnt = Signal(range(N + 1))
        iss_cnt = Signal(range(NCH + 1))
        sc = Signal(16)
        rs = Signal(8)
        first = Signal()
        E2 = Signal(signed(40))
        bestE = Signal(signed(40))
        best_sp = Signal(N)
        busy = Signal(); done = Signal(); cyc = Signal(32)
        m.d.comb += [self.busy.eq(busy), self.done.eq(done), self.cycles.eq(cyc),
                     self.spins.eq(best_sp), self.best_energy.eq(bestE[0:32])]
        with m.If(busy):
            m.d.sync += cyc.eq(cyc + 1)

        m.d.sync += iw_v.eq(0)
        step_done = Signal()
        last = Signal()
        early = Signal()
        m.d.comb += [
            early.eq(wr_v & (s2_k == Cn - 1) & imm & decided & (effp == 0) & (Cn > 1)),
            step_done.eq((iss_cnt == Cn) & ~s0_v & ~s1_v & (~s2_v | early) & ~any_pend & ~cur_v
                         & ~f1_v & decided),
            last.eq((sc + 1) >= self.n_steps),
        ]
        neg_ok = (Cn == NCH) if NCH >= 4 else Const(0, 1)
        lo1 = (fc1 << 2) < n_eff
        lo2 = (fc2 << 2) < n_eff
        hi1 = (fc1 << 2) > (n_eff + (n_eff << 1))
        hi2 = (fc2 << 2) > (n_eff + (n_eff << 1))

        with m.Switch(state):
            with m.Case(S_SETUP):
                with m.Switch(mul_idx):
                    with m.Case(0):
                        m.d.sync += [mul_a.eq(self.delta), mul_b.eq(self.dt)]
                    with m.Case(1):
                        m.d.sync += [mul_a.eq(K1), mul_b.eq(self.dt)]
                    with m.Case(2):
                        m.d.sync += [mul_a.eq(K), mul_b.eq(self.c0)]
                    with m.Case(3):
                        m.d.sync += [mul_a.eq(K), mul_b.eq(self.delta)]
                    with m.Default():
                        m.d.sync += [mul_a.eq(K), mul_b.eq(self.a_step)]
                m.d.sync += [mul_acc.eq(0), mul_cnt.eq(0), state.eq(S_MUL)]
            with m.Case(S_MUL):
                m.d.sync += [mul_acc.eq((mul_acc << 1) + addend), mul_b.eq(mul_b << 1),
                             mul_cnt.eq(mul_cnt + 1)]
                with m.If(mul_cnt == 31):
                    m.d.sync += state.eq(S_MULST)
            with m.Case(S_MULST):
                with m.Switch(mul_idx):
                    with m.Case(0):
                        m.d.sync += [K1.eq(mul_acc[0:32]), K1_18.eq(mul_acc[14:32])]
                    with m.Case(1):
                        m.d.sync += K.eq(mul_acc[0:48])
                    with m.Case(2):
                        m.d.sync += [x.eq(sat(mul_acc >> 25, MW)) for x in M2g]
                    with m.Case(3):
                        m.d.sync += m10.eq(mul_acc[0:64])
                    with m.Default():
                        m.d.sync += dm.eq(mul_acc)
                m.d.sync += mul_idx.eq(mul_idx + 1)
                with m.If(mul_idx == 4):
                    m.d.sync += state.eq(S_ICLR)
                with m.Else():
                    m.d.sync += state.eq(S_SETUP)
            with m.Case(S_ICLR):
                m.d.comb += [f_clear.eq(1), eclr.eq(1)]
                m.d.sync += [m1acc.eq(m10 << 16), jcnt.eq(0), cnt.eq(0), sig.eq(0)]
                with m.If(n_eff == 0):
                    m.d.sync += state.eq(S_IWAIT)
                with m.Else():
                    m.d.sync += state.eq(S_ISP)
            with m.Case(S_ISP):
                m.d.comb += [fsm_pk_v.eq(1), fsm_pk_j.eq(jcnt), fsm_pk_m.eq(x0[-1])]
                m.d.sync += [prng.eq(r3), iw_v.eq(1), iw_j.eq(jcnt), iw_x.eq(x0 << (XF - 14)),
                             iw_y.eq(y0), jcnt.eq(jcnt + 1)]
                with m.If(jcnt == n_eff - 1):
                    m.d.sync += [state.eq(S_IWAIT), cnt.eq(0)]
            with m.Case(S_IWAIT):
                m.d.comb += fc_clr.eq(1)
                m.d.sync += [cnt.eq(cnt + 1), imm.eq(1), neg_f.eq(0), decided.eq(1)]
                with m.If(cnt == 1):
                    m.d.sync += [iss_cnt.eq(0), sc.eq(0)]
                    m.d.sync += [x.eq(M1_0) for x in M1g]
                    with m.If(self.n_steps == 0):
                        m.d.sync += state.eq(S_FE)
                    with m.Else():
                        m.d.sync += state.eq(S_STEP)
            with m.Case(S_STEP):
                m.d.comb += [
                    pick_en.eq(imm | decided),
                    iss_v.eq((iss_cnt < Cn) | (step_done & ~last & (Cn != 0))),
                ]
                with m.If(iss_cnt == 2):
                    with m.If(~neg_ok | (lo1 & lo2)):
                        m.d.sync += [imm.eq(1), neg_f.eq(0), decided.eq(1)]
                    with m.Elif(hi1 & hi2):
                        m.d.sync += [imm.eq(1), neg_f.eq(1), decided.eq(1), sig.eq(~sig)]
                    with m.Else():
                        m.d.sync += [imm.eq(0), neg_f.eq(0), decided.eq(0)]
                with m.If(~imm & ~decided & fpv & fpl):
                    m.d.sync += decided.eq(1)
                    with m.If((ftot << 1) > n_eff):
                        m.d.sync += [neg_f.eq(1), sig.eq(~sig)]
                with m.If(step_done):
                    m.d.sync += iss_cnt.eq(1)
                    m.d.sync += [x.eq(M1_next) for x in M1g]
                    with m.If(last):
                        m.d.sync += [state.eq(S_FE), iss_cnt.eq(0)]
                with m.Elif(iss_cnt < Cn):
                    m.d.sync += iss_cnt.eq(iss_cnt + 1)
            with m.Case(S_FE):
                m.d.comb += [iss_v.eq(1), iss_e.eq(1)]
                m.d.sync += [iss_cnt.eq(iss_cnt + 1), E2.eq(0)]
                with m.If(iss_cnt == Cn - 1):
                    m.d.sync += [state.eq(S_FEW), cnt.eq(0)]
            with m.Case(S_FEW):
                m.d.sync += cnt.eq(cnt + 1)
                with m.If(cnt == 2):
                    m.d.sync += [state.eq(S_FSUM), cnt.eq(0)]
            with m.Case(S_FSUM):
                m.d.comb += eshift.eq(1)
                m.d.sync += [E2.eq(E2 + eacc[0]), cnt.eq(cnt + 1)]
                with m.If(cnt == P - 1):
                    m.d.sync += state.eq(S_FCMP)
            with m.Case(S_FCMP):
                Ecur = -(E2 >> 1)
                with m.If(first | (Ecur < bestE)):
                    m.d.sync += [bestE.eq(Ecur), best_sp.eq(sp_cur), first.eq(0)]
                m.d.sync += rs.eq(rs + 1)
                with m.If((rs + 1) >= Mux(self.n_restarts == 0, 1, self.n_restarts)):
                    m.d.sync += [state.eq(S_IDLE), busy.eq(0), done.eq(1)]
                with m.Else():
                    m.d.sync += state.eq(S_ICLR)

        with m.If(iss_v):
            m.d.sync += [x.eq(Mux(x == Cn - 1, 0, x + 1)) for x in [kreg] + kg]
            m.d.sync += [x.eq(kreg != Cn - 1) for x in frz_c]
        with m.If(~frz_c[0]):
            m.d.sync += sig_r.eq(sig)
        step_done_r = Signal()
        m.d.sync += step_done_r.eq(step_done & (state == S_STEP))
        with m.If(step_done_r):
            m.d.sync += [tv.eq(0), sc.eq(sc + 1), m1acc.eq(m1acc - dm)]

        with m.If(self.start):
            m.d.sync += [
                kreg.eq(0), sig.eq(0), tv.eq(0), *[x.eq(0) for x in frz_c],
                *[x.eq(0) for x in kg],
                state.eq(S_SETUP), mul_idx.eq(0), busy.eq(1), done.eq(0), cyc.eq(0),
                prng.eq(Mux(self.seed == 0, 0x2545F491, self.seed)),
                actv.eq(Cat(*[n_eff > i for i in range(N)])),
                Cn.eq(Mux(n_eff >= NCH, NCH, n_eff)),
                rs.eq(0), first.eq(1), bestE.eq(0), best_sp.eq(0), cur_v.eq(0),
            ]
        return m
```
