# OPUS-5.5, seed 28, iteration 2

**Status:** answered · **Tool calls:** 8 of 30 · **Tool time:** 4 of 90 min · **Output tokens:** 77,826 · [Jump to the final answer](#final-answer)

## Message sent to the model

<details>
<summary>Message (65 lines, click to open)</summary>

```text
Implement the feedback below to improve your elaborate function:

*Validation feedback* (minimum standards for the solver):

  elaboration:
    [pass] elaborates to Verilog -- 22895 lines

  simulation:
    [pass] build id reports 256 spins -- got 256
    [pass] busy asserted after start
    [pass] terminated within cycle cap
    [pass] done asserted
    [pass] busy cleared at end
    [pass] cycles counter nonzero -- 2,106

*Synthesis feedback* (yosys):

resource                 used    limit       %
----------------------------------------------
LUT4                   21,215   83,000   25.6%
FF                     36,194   83,000   43.6%
BRAM (DP16KD)             114      208   54.8%
DSP (MULT18X18D)          129      156   82.7%
logic est. (w/ carry)   39,466   83,000   47.5%

*Place and route feedback* (nextpnr-ecp5):

* PLACE AND ROUTE FEEDBACK * 

Build stopped after 48 h without completing place and route.
  placement:  HeAP 138.78s + simulated annealing
    317.85s, completed
  timing:     Max frequency for clock TRELLIS_IO_IN:
  73.90 MHz (PASS at 50.00 MHz) [pre-route]
              Max frequency for clock crg_clkout1:
  60.56 MHz (PASS at 50.00 MHz) [pre-route]
              Max frequency for clock crg_clkout0:
  87.10 MHz (PASS at 50.00 MHz) [pre-route]
  routing:    229,444 arcs to route
              after 1,342,000 router iterations and
  171,605s, 78,471 arcs remained unrouted

  post-pnr utilisation:
    TRELLIS_IO              15 /     365  4%
    DCCA                     3 /      56  5%
    DP16KD                 124 /     208  59%
    MULT18X18D             129 /     156  82%
    EHXPLLL                  1 /       4  25%
    IOLOGIC                  6 /     224  2%
    TRELLIS_FF          40,639 /  83,640  48%
    TRELLIS_COMB        51,145 /  83,640  61%
    TRELLIS_RAMW           616 /  10,455  5%

    yosys             4m15.5s   ok
    nextpnr-ecp5   2875m10.9s   stopped
    whole build    2880m05.7s                        

*FPGA feedback*:

None (build did not complete)


All rules and requirements from the first message still apply, including the
output format. You have a new, empty sandbox with the same shell/bash tool and
the same limits. This concludes the feedback for attempt 1 of 5.
```

</details>

### Tool call 1

```bash
mkdir -p /work && cd /work && ls; cat > /tmp/t.py << 'EOF'
from amaranth.hdl import *
from amaranth.lib.memory import Memory
from amaranth.back import rtlil
class T(Elaboratable):
    def __init__(self):
        self.a = Signal(8); self.b = Signal(8); self.o = Signal(16); self.ld = Signal(); self.d=Signal(16); self.ad=Signal(9); self.wa=Signal(9); self.en=Signal(8); self.q=Signal(128)
    def elaborate(self, p):
        m = Module()
        cs = []
        for g in range(4):
            c = Signal(8, init=g+1, name=f"cp{g}")
            with m.If(self.ld): m.d.sync += c.eq(self.a)
            cs.append(c)
        m.d.sync += self.o.eq(sum(cs[g]*self.b for g in range(4)))
        jm = Memory(shape=unsigned(128), depth=512, init=[])
        m.submodules.jm = jm
        wp = jm.write_port(granularity=16); rp = jm.read_port()
        m.d.comb += [wp.addr.eq(self.wa), wp.data.eq(self.d.replicate(8)), wp.en.eq(self.en), rp.addr.eq(self.ad), self.q.eq(rp.data)]
        return m
t = T()
open("/tmp/t.il","w").write(rtlil.convert(t, ports=[t.a,t.b,t.o,t.ld,t.d,t.ad,t.wa,t.en,t.q]))
EOF
python3 /tmp/t.py && yosys -q -p "read_rtlil /tmp/t.il; synth_ecp5 -top top; stat" 2>&1 | grep -E "DP16KD|MULT|TRELLIS_FF|LUT4"
```

Output:

```text
Exit code 1
[29 tool calls and 89 minutes left]
```

### Tool call 2

```bash
cd /tmp && python3 /tmp/t.py; ls -la /tmp/t.il; yosys -q -p "read_rtlil /tmp/t.il; synth_ecp5 -top top; tee -o /tmp/st.txt stat" > /tmp/y.log 2>&1; tail -5 /tmp/y.log; grep -E "DP16KD|MULT|TRELLIS_FF|LUT4" /tmp/st.txt
```

Output:

```text
-rw-r--r-- 1 1000 1000 74934 Dec 24 17:57 /tmp/t.il
        4   DP16KD
      230   LUT4
        4   MULT18X18D
       84   TRELLIS_FF
[28 tool calls and 89 minutes left]
```

### Tool call 3

```bash
mkdir -p /work && cd /work && cat > header.py << 'EOF'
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
    flips_tot = 0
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
            for i in range(n):
                if (nx[i] < 0) != (x[i] < 0):
                    flips_tot += 1
                    F += 2 * J[i] * (-1 if nx[i] < 0 else 1)
            x, u = nx, nu
            m1acc -= dm
        E2 = 0
        for i in range(n):
            s = -1 if x[i] < 0 else 1
            E2 += s * int(F[i] + h[i])
        E = -(E2 >> 1)
        sp = sum((1 << i) for i in range(n) if x[i] >= 0)
        if best is None or E < best: best, bsp = E, sp
    if stats is not None: stats['flips'] = flips_tot
    return best, bsp
def energy(J, h, sp, n):
    s = np.array([1 if (sp >> i) & 1 else -1 for i in range(n)])
    Jm = np.array(J)[:n, :n].astype(np.int64); hv = np.array(h[:n]).astype(np.int64)
    return int(-(s @ Jm @ s) // 2 - hv @ s)
def make_inst(seed, n, items, nb=(1, 3)):
    rng = np.random.default_rng(seed)
    bundles = [rng.choice(items, size=rng.integers(*nb), replace=False) for _ in range(n)]
    v = np.array([rng.uniform(0.5, 1.5) * len(b) for b in bundles]); v = v / v.max() * 0.5
    conf = np.zeros((n, n), bool)
    for i in range(n):
        for j in range(i + 1, n):
            if len(set(bundles[i]) & set(bundles[j])) > 0: conf[i, j] = conf[j, i] = True
    J = np.where(conf, -2208, 0).astype(int)
    deg = conf.sum(1)
    hf = v / 2 - 0.1348 * deg * 0.25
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
J, h, conf, v = make_inst(int(os.environ.get("INST", 3)), N, int(os.environ.get("ITEMS", 16)))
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
print(f"N={N} n={n} steps={steps} rest={rest} dt={dt} c0={c0}: HW E={res['E']} cyc={res['cycles']} | MOD E={Em} flips={st['flips']} | match={ok} wall={wall:.1f}s")
EOF
cat > gen.py << 'EOF'
import sbcore
from amaranth.back import rtlil
d=sbcore.SBCore()
t=rtlil.convert(d, name="top", ports=[d.start,d.n_spins,d.n_steps,d.n_restarts,d.seed,d.dt,d.c0,d.delta,d.a_step,d.ld_target,d.ld_index,d.ld_data,d.ld_en,d.done,d.busy,d.spins,d.best_energy,d.cycles])
open("top.il","w").write(t)
EOF
echo done
```

Output:

```text
done
[27 tool calls and 89 minutes left]
```

### Tool call 4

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
        LW = NCH * W                      # per-lane J word (8 columns)
        DEPTH = 2 * N                     # rows 0..N-1 = J, last row stays zero
        AB = (DEPTH - 1).bit_length()
        ZROW = DEPTH - 1
        FW = 26                           # coupling-sum accumulator, Q11.14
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
        f1_v = Signal(); f1_m = Signal(); f1_1x = Signal()
        m.d.sync += [pa_v.eq(pk_v), pa_j.eq(Mux(pk_v, pk_j, ZROW)), pa_m.eq((pk_m ^ sig) & pk_v),
                     pa_1x.eq(pk_1x),
                     f1_v.eq(pa_v), f1_m.eq(pa_m), f1_1x.eq(pa_1x)]
        f_clear = Signal()
        f_clear_r = Signal()
        m.d.sync += f_clear_r.eq(f_clear)

        # ------------------------------------------------------------------ control / shared regs
        actv = Signal(N)
        Cn = Signal(range(NCH + 1))
        n_eff = Signal(range(N + 1))
        m.d.comb += n_eff.eq(Mux(self.n_spins > N, N, self.n_spins))

        iss_v = Signal(); iss_e = Signal()
        kreg = Signal(KB)
        s0_v = Signal(); s0_k = Signal(KB); s0_e = Signal()
        s1_v = Signal(); s1_k = Signal(KB); s1_e = Signal()
        s2_v = Signal(); s2_k = Signal(KB); s2_e = Signal()
        m.d.sync += [s0_v.eq(iss_v), s0_k.eq(kreg), s0_e.eq(iss_e),
                     s1_v.eq(s0_v), s1_k.eq(s0_k), s1_e.eq(s0_e),
                     s2_v.eq(s1_v), s2_k.eq(s1_k), s2_e.eq(s1_e)]
        M1g = [Signal(signed(MW), init=g + 1, name=f"M1g{g}") for g in range(NG)]
        M2g = [Signal(signed(MW), init=g + 1, name=f"M2g{g}") for g in range(NG)]
        negmode = Signal()

        iw_v = Signal(); iw_j = Signal(JB); iw_x = Signal(signed(XW)); iw_y = Signal(signed(16))
        K1_18 = Signal(signed(18))
        iw_u = Signal(signed(UW))
        m.d.comb += iw_u.eq((K1_18 * iw_y) >> 4)

        push_mask = Signal(P); push_sgn = Signal(P); flipv = Signal(P)
        sp_cur = Signal(N)
        eclr = Signal(); eshift = Signal()
        eacc = [Signal(signed(32), name=f"eacc{l}") for l in range(P)]

        for l in range(P):
            g = l // GL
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
                         hr.addr.eq(kreg)]
            lm = Memory(shape=unsigned(XW + UW), depth=NCH, init=[])
            m.submodules[f"lm{l}"] = lm
            lr = lm.read_port(domain="comb")
            lw = lm.write_port()
            m.d.comb += lr.addr.eq(kreg)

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
            m.d.comb += gsel.eq(Array(Gl)[kreg])
            hx = Signal(signed(FW), name=f"hx{l}")
            m.d.comb += hx.eq(hr.data.as_signed())
            gx = Signal(FW, name=f"gx{l}")
            m.d.comb += gx.eq(gsel.as_unsigned() ^ sig.replicate(FW))
            fsum = Signal(signed(FW), name=f"fsum{l}")
            m.d.comb += fsum.eq((Cat(Const(1, 1), hx.as_unsigned()) + Cat(sig, gx))[1:FW + 1])
            asel = Array([actv[l * NCH + k] for k in range(NCH)])[kreg]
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
            ev = Signal(signed(32), name=f"ev{l}")
            m.d.comb += ev.eq(s0_F + s0_h)
            eneg = s0_x[-1]
            evx = Signal(32, name=f"evx{l}")
            m.d.comb += evx.eq(ev.as_unsigned() ^ eneg.replicate(32))
            esum = (Cat(Const(1, 1), eacc[l].as_unsigned()) + Cat(eneg, evx))[1:33]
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
            flip = s2_a & (neg ^ s2_xs)
            m.d.comb += [flipv[l].eq(flip),
                         push_mask[l].eq(Mux(negmode, s2_a & ~(neg ^ s2_xs), flip)),
                         push_sgn[l].eq(neg)]
            with m.If(iw_v & (iw_j[KB:JB] == l)):
                m.d.comb += [lw.addr.eq(iw_j[0:KB]), lw.data.eq(Cat(iw_x, iw_u)), lw.en.eq(1)]
            with m.Else():
                m.d.comb += [lw.addr.eq(s2_k), lw.data.eq(Cat(x_out, u_out)),
                             lw.en.eq(s2_v & ~s2_e & s2_a)]

        # ------------------------------------------------------------------ flip counter
        flipr = Signal(P, reset_less=True)
        fpv = Signal()
        m.d.sync += [flipr.eq(flipv), fpv.eq(s2_v & ~s2_e)]
        fc = Signal(range(N + 1))
        fc_clr = Signal()
        with m.If(fc_clr):
            m.d.sync += fc.eq(0)
        with m.Elif(fpv):
            m.d.sync += fc.eq(fc + tree_sum([flipr[i] for i in range(P)]))

        # ------------------------------------------------------------------ flip queue
        QD = NCH
        QB = max(1, (QD - 1).bit_length())
        q_k = Array([Signal(KB, name=f"q_k{q}") for q in range(QD)])
        q_mask = Array([Signal(P, name=f"q_mask{q}") for q in range(QD)])
        q_sgn = Array([Signal(P, name=f"q_sgn{q}") for q in range(QD)])
        q_wp = Signal(QB); q_rp = Signal(QB); q_cnt = Signal(range(QD + 1))
        cur_v = Signal(); cur_k = Signal(KB); cur_mask = Signal(P); cur_sgn = Signal(P)
        push_v = Signal()
        m.d.comb += push_v.eq(s2_v & ~s2_e & (push_mask != 0))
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
        q_empty = Signal()
        m.d.comb += q_empty.eq(q_cnt == 0)
        pop = Signal(); enq = Signal()
        m.d.comb += [pop.eq(need_load & ~q_empty),
                     enq.eq(push_v & ~(need_load & q_empty))]
        with m.If(need_load):
            with m.If(~q_empty):
                m.d.sync += [cur_v.eq(1), cur_k.eq(q_k[q_rp]), cur_mask.eq(q_mask[q_rp]), cur_sgn.eq(q_sgn[q_rp])]
            with m.Elif(push_v):
                m.d.sync += [cur_v.eq(1), cur_k.eq(s2_k), cur_mask.eq(push_mask), cur_sgn.eq(push_sgn)]
            with m.Else():
                m.d.sync += cur_v.eq(0)
        with m.Elif(do_pick):
            m.d.sync += cur_mask.eq(rest)
        with m.If(enq):
            m.d.sync += [q_k[q_wp].eq(s2_k), q_mask[q_wp].eq(push_mask), q_sgn[q_wp].eq(push_sgn),
                         q_wp.eq(q_wp + 1)]
        with m.If(pop):
            m.d.sync += q_rp.eq(q_rp + 1)
        m.d.sync += q_cnt.eq(q_cnt + enq - pop)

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
        m.d.comb += [
            step_done.eq((iss_cnt == Cn) & ~s0_v & ~s1_v & ~s2_v & q_empty & ~cur_v & ~pa_v & ~f1_v),
            last.eq((sc + 1) >= self.n_steps),
        ]
        neg_ok = (Cn == NCH) if NCH >= 4 else Const(0, 1)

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
                m.d.sync += [cnt.eq(cnt + 1), negmode.eq(0)]
                with m.If(cnt == 1):
                    m.d.sync += [iss_cnt.eq(0), sc.eq(0)]
                    m.d.sync += [x.eq(M1_0) for x in M1g]
                    with m.If(self.n_steps == 0):
                        m.d.sync += state.eq(S_FE)
                    with m.Else():
                        m.d.sync += state.eq(S_STEP)
            with m.Case(S_STEP):
                m.d.comb += [
                    pick_en.eq(Mux(negmode, iss_cnt == Cn, (iss_cnt + 3) >= Cn)),
                    iss_v.eq((iss_cnt < Cn) | (step_done & ~last & (Cn != 0))),
                ]
                with m.If(iss_cnt == 1):
                    m.d.comb += fc_clr.eq(1)
                    m.d.sync += negmode.eq(neg_ok & ((fc << 1) > n_eff))
                with m.If(negmode & iss_v & (iss_cnt == Cn - 1)):
                    m.d.sync += sig.eq(~sig)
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
            m.d.sync += kreg.eq(Mux(kreg == Cn - 1, 0, kreg + 1))

        with m.If(self.start):
            m.d.sync += [
                kreg.eq(0), sig.eq(0), negmode.eq(0),
                state.eq(S_SETUP), mul_idx.eq(0), busy.eq(1), done.eq(0), cyc.eq(0),
                prng.eq(Mux(self.seed == 0, 0x2545F491, self.seed)),
                actv.eq(Cat(*[n_eff > i for i in range(N)])),
                Cn.eq(Mux(n_eff >= NCH, NCH, n_eff)),
                rs.eq(0), first.eq(1), bestE.eq(0), best_sp.eq(0),
                q_wp.eq(0), q_rp.eq(0), q_cnt.eq(0), cur_v.eq(0),
            ]
        return m
EOF
cat header.py elab.py > sbcore.py
(NSP=64 NACT=64 STEPS=40 REST=2 timeout 800 python3 tb.py > t64a.log 2>&1 &)
(NSP=64 NACT=45 STEPS=50 REST=3 C0=8192 timeout 800 python3 tb.py > t64b.log 2>&1 &)
(NSP=256 BACK=1 STEPS=40 REST=2 DT=20480 C0=8192 timeout 800 python3 tb.py > t256a.log 2>&1 &)
NSP=256 BACK=1 STEPS=60 REST=2 DT=1638 C0=2048 ITEMS=32 timeout 800 python3 tb.py; sleep 25; cat t64a.log t64b.log t256a.log
```

Output:

```text
N=256 n=256 steps=60 rest=2 dt=1638 c0=2048: HW E=-603499 cyc=2407 | MOD E=-603499 flips=448 | match=True wall=18.0s
N=64 n=64 steps=40 rest=2 dt=8192 c0=2048: HW E=-89897 cyc=1382 | MOD E=-89897 flips=515 | match=True wall=17.9s
N=64 n=45 steps=50 rest=3 dt=8192 c0=8192: HW E=-84781 cyc=1955 | MOD E=-84781 flips=619 | match=True wall=19.2s
N=256 n=256 steps=40 rest=2 dt=20480 c0=8192: HW E=13769127 cyc=2173 | MOD E=13769127 flips=20121 | match=True wall=16.0s
[26 tool calls and 89 minutes left]
```

### Tool call 5

```bash
cd /work && (NSP=256 BACK=1 STEPS=50 REST=2 DT=20480 C0=2048 ITEMS=32 timeout 800 python3 tb.py > t1.log 2>&1 &) ; (NSP=256 BACK=1 STEPS=50 REST=1 DT=16384 C0=8192 ITEMS=32 INST=7 timeout 800 python3 tb.py > t2.log 2>&1 &); (NSP=256 BACK=1 NACT=200 STEPS=50 REST=2 DT=16384 C0=2048 timeout 800 python3 tb.py > t3.log 2>&1 &); python3 gen.py && time (timeout 840 yosys -q -p "read_rtlil top.il; synth_ecp5 -top top; tee -o stat.txt stat" > yosys.log 2>&1); grep -E "DP16KD|MULT18|LUT4|TRELLIS_FF|CCU2C|DPR16|PFUMX|L6MUX|cells" stat.txt | head -20; sleep 5; cat t1.log t2.log t3.log
```

<details>
<summary>Output (17 lines, click to open)</summary>

```text

real	1m10.879s
user	1m15.315s
sys	0m1.196s
    60324 cells
     8910   CCU2C
      128   DP16KD
     1685   L6MUX21
    24988   LUT4
      129   MULT18X18D
     3294   PFUMX
      576   TRELLIS_DPR16X4
    20614   TRELLIS_FF
N=256 n=256 steps=50 rest=2 dt=20480 c0=2048: HW E=-15099 cyc=8028 | MOD E=-15099 flips=15517 | match=True wall=52.6s
N=256 n=256 steps=50 rest=1 dt=16384 c0=8192: HW E=6371290 cyc=1621 | MOD E=6371290 flips=12310 | match=True wall=12.3s
N=256 n=200 steps=50 rest=2 dt=16384 c0=2048: HW E=-338661 cyc=8556 | MOD E=-338661 flips=8204 | match=True wall=50.7s
[25 tool calls and 87 minutes left]
```

</details>

### Tool call 6

```bash
cd /work && cp elab.py elab_v2a.py && python3 - << 'EOF'
s = open("elab.py").read()
s = s.replace("FW = 26                           # coupling-sum accumulator, Q11.14",
              "FW = 25                           # coupling-sum accumulator, Q10.14")
# replicated control copies (distinct init values keep yosys from merging them)
s = s.replace("""        f1_v = Signal(); f1_m = Signal(); f1_1x = Signal()
        m.d.sync += [pa_v.eq(pk_v), pa_j.eq(Mux(pk_v, pk_j, ZROW)), pa_m.eq((pk_m ^ sig) & pk_v),
                     pa_1x.eq(pk_1x),
                     f1_v.eq(pa_v), f1_m.eq(pa_m), f1_1x.eq(pa_1x)]
        f_clear = Signal()
        f_clear_r = Signal()
        m.d.sync += f_clear_r.eq(f_clear)""", """        f1_v = Signal()
        f1_mc = [Signal(init=q, name=f"f1_m{q}") for q in range(2)]
        f1_xc = [Signal(init=q, name=f"f1_1x{q}") for q in range(2)]
        m.d.sync += [pa_v.eq(pk_v), pa_j.eq(Mux(pk_v, pk_j, ZROW)), pa_m.eq((pk_m ^ sig) & pk_v),
                     pa_1x.eq(pk_1x), f1_v.eq(pa_v)]
        m.d.sync += [x.eq(pa_m) for x in f1_mc] + [x.eq(pa_1x) for x in f1_xc]
        f_clear = Signal()
        f_clr_c = [Signal(init=q, name=f"f_clr{q}") for q in range(2)]
        m.d.sync += [x.eq(f_clear) for x in f_clr_c]""")
s = s.replace("""        kreg = Signal(KB)
""", """        kreg = Signal(KB)
        kg = [Signal(KB, init=(g + 1) % (1 << KB), name=f"kg{g}") for g in range(NG)]
""")
s = s.replace("""        for l in range(P):
            g = l // GL
""", """        for l in range(P):
            g = l // GL
            hq = (2 * l) // P
            f1_m = f1_mc[hq]; f1_1x = f1_xc[hq]; f_clear_r = f_clr_c[hq]
            kl = kg[g]
""")
s = s.replace("hr.addr.eq(kreg)]", "hr.addr.eq(kl)]")
s = s.replace("m.d.comb += lr.addr.eq(kreg)", "m.d.comb += lr.addr.eq(kl)")
s = s.replace("m.d.comb += gsel.eq(Array(Gl)[kreg])", "m.d.comb += gsel.eq(Array(Gl)[kl])")
s = s.replace("asel = Array([actv[l * NCH + k] for k in range(NCH)])[kreg]", "asel = Array([actv[l * NCH + k] for k in range(NCH)])[kl]")
s = s.replace("eacc = [Signal(signed(32), name=f\"eacc{l}\") for l in range(P)]", "eacc = [Signal(signed(29), name=f\"eacc{l}\") for l in range(P)]")
s = s.replace("""            ev = Signal(signed(32), name=f"ev{l}")
            m.d.comb += ev.eq(s0_F + s0_h)
            eneg = s0_x[-1]
            evx = Signal(32, name=f"evx{l}")
            m.d.comb += evx.eq(ev.as_unsigned() ^ eneg.replicate(32))
            esum = (Cat(Const(1, 1), eacc[l].as_unsigned()) + Cat(eneg, evx))[1:33]""", """            ev = Signal(signed(29), name=f"ev{l}")
            m.d.comb += ev.eq(s0_F + s0_h)
            eneg = s0_x[-1]
            evx = Signal(29, name=f"evx{l}")
            m.d.comb += evx.eq(ev.as_unsigned() ^ eneg.replicate(29))
            esum = (Cat(Const(1, 1), eacc[l].as_unsigned()) + Cat(eneg, evx))[1:30]""")
s = s.replace("""        with m.If(iss_v):
            m.d.sync += kreg.eq(Mux(kreg == Cn - 1, 0, kreg + 1))
""", """        with m.If(iss_v):
            m.d.sync += [x.eq(Mux(x == Cn - 1, 0, x + 1)) for x in [kreg] + kg]
""")
s = s.replace("""                kreg.eq(0), sig.eq(0), negmode.eq(0),""", """                kreg.eq(0), sig.eq(0), negmode.eq(0),
                *[x.eq(0) for x in kg],""")
open("elab.py", "w").write(s)
EOF
grep -n "kreg\b" elab.py | head; cat header.py elab.py > sbcore.py
(NSP=64 NACT=64 STEPS=40 REST=2 timeout 800 python3 tb.py > t64a.log 2>&1 &)
(NSP=64 NACT=45 STEPS=50 REST=3 C0=8192 timeout 800 python3 tb.py > t64b.log 2>&1 &)
(NSP=256 BACK=1 STEPS=40 REST=2 DT=20480 C0=8192 timeout 800 python3 tb.py > t256a.log 2>&1 &)
(NSP=256 BACK=1 STEPS=30 REST=2 DT=20480 C0=2048 ITEMS=32 timeout 800 python3 tb.py > t256c.log 2>&1 &)
NSP=256 BACK=1 STEPS=60 REST=2 DT=1638 C0=2048 ITEMS=32 timeout 800 python3 tb.py; python3 gen.py && (timeout 840 yosys -q -p "read_rtlil top.il; synth_ecp5 -top top; tee -o stat.txt stat" > yosys.log 2>&1); grep -E "DP16KD|MULT18|LUT4|TRELLIS_FF|CCU2C|DPR16|PFUMX|L6MUX|cells" stat.txt | head -20; sleep 2; cat t64a.log t64b.log t256a.log t256c.log
```

<details>
<summary>Output (19 lines, click to open)</summary>

```text
78:        kreg = Signal(KB)
83:        m.d.sync += [s0_v.eq(iss_v), s0_k.eq(kreg), s0_e.eq(iss_e),
424:            m.d.sync += [x.eq(Mux(x == Cn - 1, 0, x + 1)) for x in [kreg] + kg]
428:                kreg.eq(0), sig.eq(0), negmode.eq(0),
N=256 n=256 steps=60 rest=2 dt=1638 c0=2048: HW E=-603499 cyc=2407 | MOD E=-603499 flips=448 | match=True wall=22.1s
    55273 cells
     8526   CCU2C
      128   DP16KD
      681   L6MUX21
    22722   LUT4
      129   MULT18X18D
     2266   PFUMX
      576   TRELLIS_DPR16X4
    20245   TRELLIS_FF
N=64 n=64 steps=40 rest=2 dt=8192 c0=2048: HW E=-89897 cyc=1382 | MOD E=-89897 flips=515 | match=True wall=21.4s
N=64 n=45 steps=50 rest=3 dt=8192 c0=8192: HW E=-84781 cyc=1955 | MOD E=-84781 flips=619 | match=True wall=23.2s
N=256 n=256 steps=40 rest=2 dt=20480 c0=8192: HW E=13769127 cyc=2173 | MOD E=13769127 flips=20121 | match=True wall=19.7s
N=256 n=256 steps=30 rest=2 dt=20480 c0=2048: HW E=-308493 cyc=5221 | MOD E=-308493 flips=9337 | match=True wall=33.7s
[24 tool calls and 86 minutes left]
```

</details>

### Tool call 7

```bash
cd /work && cp elab.py elab_v2.py && cat elab.py
```

<details>
<summary>Output (410 lines, click to open)</summary>

```text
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
        LW = NCH * W                      # per-lane J word (8 columns)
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
        negmode = Signal()

        iw_v = Signal(); iw_j = Signal(JB); iw_x = Signal(signed(XW)); iw_y = Signal(signed(16))
        K1_18 = Signal(signed(18))
        iw_u = Signal(signed(UW))
        m.d.comb += iw_u.eq((K1_18 * iw_y) >> 4)

        push_mask = Signal(P); push_sgn = Signal(P); flipv = Signal(P)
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
                         hi.eq(~neg & ~((top ==
... [1,490 characters cut] ...
([Signal(P, name=f"q_mask{q}") for q in range(QD)])
        q_sgn = Array([Signal(P, name=f"q_sgn{q}") for q in range(QD)])
        q_wp = Signal(QB); q_rp = Signal(QB); q_cnt = Signal(range(QD + 1))
        cur_v = Signal(); cur_k = Signal(KB); cur_mask = Signal(P); cur_sgn = Signal(P)
        push_v = Signal()
        m.d.comb += push_v.eq(s2_v & ~s2_e & (push_mask != 0))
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
        q_empty = Signal()
        m.d.comb += q_empty.eq(q_cnt == 0)
        pop = Signal(); enq = Signal()
        m.d.comb += [pop.eq(need_load & ~q_empty),
                     enq.eq(push_v & ~(need_load & q_empty))]
        with m.If(need_load):
            with m.If(~q_empty):
                m.d.sync += [cur_v.eq(1), cur_k.eq(q_k[q_rp]), cur_mask.eq(q_mask[q_rp]), cur_sgn.eq(q_sgn[q_rp])]
            with m.Elif(push_v):
                m.d.sync += [cur_v.eq(1), cur_k.eq(s2_k), cur_mask.eq(push_mask), cur_sgn.eq(push_sgn)]
            with m.Else():
                m.d.sync += cur_v.eq(0)
        with m.Elif(do_pick):
            m.d.sync += cur_mask.eq(rest)
        with m.If(enq):
            m.d.sync += [q_k[q_wp].eq(s2_k), q_mask[q_wp].eq(push_mask), q_sgn[q_wp].eq(push_sgn),
                         q_wp.eq(q_wp + 1)]
        with m.If(pop):
            m.d.sync += q_rp.eq(q_rp + 1)
        m.d.sync += q_cnt.eq(q_cnt + enq - pop)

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
        m.d.comb += [
            step_done.eq((iss_cnt == Cn) & ~s0_v & ~s1_v & ~s2_v & q_empty & ~cur_v & ~pa_v & ~f1_v),
            last.eq((sc + 1) >= self.n_steps),
        ]
        neg_ok = (Cn == NCH) if NCH >= 4 else Const(0, 1)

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
                m.d.sync += [cnt.eq(cnt + 1), negmode.eq(0)]
                with m.If(cnt == 1):
                    m.d.sync += [iss_cnt.eq(0), sc.eq(0)]
                    m.d.sync += [x.eq(M1_0) for x in M1g]
                    with m.If(self.n_steps == 0):
                        m.d.sync += state.eq(S_FE)
                    with m.Else():
                        m.d.sync += state.eq(S_STEP)
            with m.Case(S_STEP):
                m.d.comb += [
                    pick_en.eq(Mux(negmode, iss_cnt == Cn, (iss_cnt + 3) >= Cn)),
                    iss_v.eq((iss_cnt < Cn) | (step_done & ~last & (Cn != 0))),
                ]
                with m.If(iss_cnt == 1):
                    m.d.comb += fc_clr.eq(1)
                    m.d.sync += negmode.eq(neg_ok & ((fc << 1) > n_eff))
                with m.If(negmode & iss_v & (iss_cnt == Cn - 1)):
                    m.d.sync += sig.eq(~sig)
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

        with m.If(self.start):
            m.d.sync += [
                kreg.eq(0), sig.eq(0), negmode.eq(0),
                *[x.eq(0) for x in kg],
                state.eq(S_SETUP), mul_idx.eq(0), busy.eq(1), done.eq(0), cyc.eq(0),
                prng.eq(Mux(self.seed == 0, 0x2545F491, self.seed)),
                actv.eq(Cat(*[n_eff > i for i in range(N)])),
                Cn.eq(Mux(n_eff >= NCH, NCH, n_eff)),
                rs.eq(0), first.eq(1), bestE.eq(0), best_sp.eq(0),
                q_wp.eq(0), q_rp.eq(0), q_cnt.eq(0), cur_v.eq(0),
            ]
        return m
[23 tool calls and 86 minutes left]
```

</details>

### Tool call 8

```bash
cd /work && grep -n "S3 : wall" elab.py && sed -n '/S3 : wall/,/q_mask = Array/p' elab.py
```

<details>
<summary>Output (38 lines, click to open)</summary>

```text
193:            # S3 : wall, write-back, flip detect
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
            flip = s2_a & (neg ^ s2_xs)
            m.d.comb += [flipv[l].eq(flip),
                         push_mask[l].eq(Mux(negmode, s2_a & ~(neg ^ s2_xs), flip)),
                         push_sgn[l].eq(neg)]
            with m.If(iw_v & (iw_j[KB:JB] == l)):
                m.d.comb += [lw.addr.eq(iw_j[0:KB]), lw.data.eq(Cat(iw_x, iw_u)), lw.en.eq(1)]
            with m.Else():
                m.d.comb += [lw.addr.eq(s2_k), lw.data.eq(Cat(x_out, u_out)),
                             lw.en.eq(s2_v & ~s2_e & s2_a)]

        # ------------------------------------------------------------------ flip counter
        flipr = Signal(P, reset_less=True)
        fpv = Signal()
        m.d.sync += [flipr.eq(flipv), fpv.eq(s2_v & ~s2_e)]
        fc = Signal(range(N + 1))
        fc_clr = Signal()
        with m.If(fc_clr):
            m.d.sync += fc.eq(0)
        with m.Elif(fpv):
            m.d.sync += fc.eq(fc + tree_sum([flipr[i] for i in range(P)]))

        # ------------------------------------------------------------------ flip queue
        QD = NCH
        QB = max(1, (QD - 1).bit_length())
        q_k = Array([Signal(KB, name=f"q_k{q}") for q in range(QD)])
        q_mask = Array([Signal(P, name=f"q_mask{q}") for q in range(QD)])
[22 tool calls and 86 minutes left]
```

</details>

## Final answer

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
        LW = NCH * W                      # per-lane J word (8 columns)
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
        negmode = Signal()

        iw_v = Signal(); iw_j = Signal(JB); iw_x = Signal(signed(XW)); iw_y = Signal(signed(16))
        K1_18 = Signal(signed(18))
        iw_u = Signal(signed(UW))
        m.d.comb += iw_u.eq((K1_18 * iw_y) >> 4)

        push_mask = Signal(P); push_sgn = Signal(P); flipv = Signal(P)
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
            flip = s2_a & (neg ^ s2_xs)
            m.d.comb += [flipv[l].eq(flip),
                         push_mask[l].eq(Mux(negmode, s2_a & ~(neg ^ s2_xs), flip)),
                         push_sgn[l].eq(neg)]
            with m.If(iw_v & (iw_j[KB:JB] == l)):
                m.d.comb += [lw.addr.eq(iw_j[0:KB]), lw.data.eq(Cat(iw_x, iw_u)), lw.en.eq(1)]
            with m.Else():
                m.d.comb += [lw.addr.eq(s2_k), lw.data.eq(Cat(x_out, u_out)),
                             lw.en.eq(s2_v & ~s2_e & s2_a)]

        # ------------------------------------------------------------------ flip counter
        flipr = Signal(P, reset_less=True)
        fpv = Signal()
        m.d.sync += [flipr.eq(flipv), fpv.eq(s2_v & ~s2_e)]
        fc = Signal(range(N + 1))
        fc_clr = Signal()
        with m.If(fc_clr):
            m.d.sync += fc.eq(0)
        with m.Elif(fpv):
            m.d.sync += fc.eq(fc + tree_sum([flipr[i] for i in range(P)]))

        # ------------------------------------------------------------------ flip queue
        QD = NCH
        QB = max(1, (QD - 1).bit_length())
        q_k = Array([Signal(KB, name=f"q_k{q}") for q in range(QD)])
        q_mask = Array([Signal(P, name=f"q_mask{q}") for q in range(QD)])
        q_sgn = Array([Signal(P, name=f"q_sgn{q}") for q in range(QD)])
        q_wp = Signal(QB); q_rp = Signal(QB); q_cnt = Signal(range(QD + 1))
        cur_v = Signal(); cur_k = Signal(KB); cur_mask = Signal(P); cur_sgn = Signal(P)
        push_v = Signal()
        m.d.comb += push_v.eq(s2_v & ~s2_e & (push_mask != 0))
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
        q_empty = Signal()
        m.d.comb += q_empty.eq(q_cnt == 0)
        pop = Signal(); enq = Signal()
        m.d.comb += [pop.eq(need_load & ~q_empty),
                     enq.eq(push_v & ~(need_load & q_empty))]
        with m.If(need_load):
            with m.If(~q_empty):
                m.d.sync += [cur_v.eq(1), cur_k.eq(q_k[q_rp]), cur_mask.eq(q_mask[q_rp]), cur_sgn.eq(q_sgn[q_rp])]
            with m.Elif(push_v):
                m.d.sync += [cur_v.eq(1), cur_k.eq(s2_k), cur_mask.eq(push_mask), cur_sgn.eq(push_sgn)]
            with m.Else():
                m.d.sync += cur_v.eq(0)
        with m.Elif(do_pick):
            m.d.sync += cur_mask.eq(rest)
        with m.If(enq):
            m.d.sync += [q_k[q_wp].eq(s2_k), q_mask[q_wp].eq(push_mask), q_sgn[q_wp].eq(push_sgn),
                         q_wp.eq(q_wp + 1)]
        with m.If(pop):
            m.d.sync += q_rp.eq(q_rp + 1)
        m.d.sync += q_cnt.eq(q_cnt + enq - pop)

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
        m.d.comb += [
            step_done.eq((iss_cnt == Cn) & ~s0_v & ~s1_v & ~s2_v & q_empty & ~cur_v & ~pa_v & ~f1_v),
            last.eq((sc + 1) >= self.n_steps),
        ]
        neg_ok = (Cn == NCH) if NCH >= 4 else Const(0, 1)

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
                m.d.sync += [cnt.eq(cnt + 1), negmode.eq(0)]
                with m.If(cnt == 1):
                    m.d.sync += [iss_cnt.eq(0), sc.eq(0)]
                    m.d.sync += [x.eq(M1_0) for x in M1g]
                    with m.If(self.n_steps == 0):
                        m.d.sync += state.eq(S_FE)
                    with m.Else():
                        m.d.sync += state.eq(S_STEP)
            with m.Case(S_STEP):
                m.d.comb += [
                    pick_en.eq(Mux(negmode, iss_cnt == Cn, (iss_cnt + 3) >= Cn)),
                    iss_v.eq((iss_cnt < Cn) | (step_done & ~last & (Cn != 0))),
                ]
                with m.If(iss_cnt == 1):
                    m.d.comb += fc_clr.eq(1)
                    m.d.sync += negmode.eq(neg_ok & ((fc << 1) > n_eff))
                with m.If(negmode & iss_v & (iss_cnt == Cn - 1)):
                    m.d.sync += sig.eq(~sig)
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

        with m.If(self.start):
            m.d.sync += [
                kreg.eq(0), sig.eq(0), negmode.eq(0),
                *[x.eq(0) for x in kg],
                state.eq(S_SETUP), mul_idx.eq(0), busy.eq(1), done.eq(0), cyc.eq(0),
                prng.eq(Mux(self.seed == 0, 0x2545F491, self.seed)),
                actv.eq(Cat(*[n_eff > i for i in range(N)])),
                Cn.eq(Mux(n_eff >= NCH, NCH, n_eff)),
                rs.eq(0), first.eq(1), bestE.eq(0), best_sp.eq(0),
                q_wp.eq(0), q_rp.eq(0), q_cnt.eq(0), cur_v.eq(0),
            ]
        return m
```
