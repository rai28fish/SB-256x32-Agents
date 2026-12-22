# OPUS-5.5, seed 28, iteration 1

**Status:** answered · **Tool calls:** 12 of 30 · **Tool time:** 4 of 90 min · **Output tokens:** 187,123 · [Jump to the final answer](#final-answer)

## Message sent to the model

<details>
<summary>Message (265 lines, click to open)</summary>

````text
Context: this is an academic research task in combinatorial optimization. The
design solves the Winner Determination Problem for a sealed-bid combinatorial
auction: given 256 bids, each requesting a bundle of items from a pool of 32, and
each with a stated value, choose the set of winning bids that maximizes total
revenue subject to no item being sold twice. The accelerator below is a heuristic
optimizer for that allocation problem, benchmarked against an exact ILP solver
and a CPU implementation of the same algorithm.

You are writing one method of an Amaranth HDL 0.5.x design: the body of
`SBCore.elaborate(self, platform)`. Everything else already exists and is frozen.

=== SPECIFICATION ===

Discrete Simulated Bifurcation (dSB) Ising solver -- Wishbone B4 slave.

  Requires Amaranth HDL 0.5.x.

  A 256-spin hardware heuristic solver for the Winner Determination Problem (WDP),
  exposed as a memory-mapped Wishbone register file. The core minimizes Ising
  energy over spins s_i in {-1, +1}; the host has already encoded the auction into
  a coupling matrix J and local fields h. Each solve runs N_RESTARTS independent
  dSB trajectories, and the lowest-energy configuration across all trajectories
  is kept as the result. With restarts run sequentially, wall-clock cost is
  n_steps * n_restarts * (cycles per step), where cycles per step is the
  implementer's choice.

  Sign convention (do not invert):

    The core minimizes E = -sum_{i<j} J_ij s_i s_j - sum_i h_i s_i.
    The host supplies J and h already signed such that minimizing E maximizes
    auction revenue. J is symmetric (J_ij = J_ji) with a zero diagonal; bid
    values live entirely in h. The row sum in the update below is the gradient
    of this energy only because J is symmetric.

  Algorithm. At the start of each restart, x_i and y_i are initialised to
  pseudo-random values drawn uniformly from [-0.1, 0.1] by the PRNG seeded from
  word 8, and a is reset to 0. Then, per step, for each spin i:

    y_i <- y_i + [ -(delta - a) * x_i + c0 * (sum_j J_ij * sign(x_j) + h_i) ] * dt
    x_i <- x_i + delta * y_i * dt
    if |x_i| > 1:  x_i <- sign(x_i),  y_i <- 0      # inelastic wall
    a   <- a + a_step                               # pump ramp, 0 -> delta

  All spins update from the same step's x values (synchronous update). After
  n_steps, the final spins are s_i = sign(x_i), the energy E of that
  configuration is computed, and it replaces the stored best if lower.

  Spins with index >= n_spins are inactive: excluded from every coupling sum,
  excluded from the energy, and reported as 0 in the spin bitmask.

  Hardware note: because dSB uses sign(x_j) rather than x_j in the coupling sum,
  sum_j J_ij * sign(x_j) is a sum of +J_ij / -J_ij terms -- an add/subtract tree,
  not a multiply-accumulate. No DSP blocks are required for the coupling update.
  The accumulator must be wide enough that a 256-term sum of Q2.14 values never
  overflows. This is also why the CPU baseline runs simulated-bifurcation with
  mode="discrete": both solvers execute the same algorithm, so the comparison
  measures the hardware, not the algorithm.

  Budget: target is the Lattice ECP5-5G (LFE5UM5G-85F). The LiteX SoC already
  consumes roughly 6% of logic and 11% of block RAM; the rest is available. The
  design must meet timing at the system clock. J storage is 65,536 * 16 bits =
  1 Mbit, about 27% of the device's block RAM (208 DP16KD x 18 kbit), so block
  RAM is a real budget here, alongside coupling-sum parallelism.

  Register map (32-bit word offsets; byte offset = 4 * word offset):

    word  0   W: bit0 = start (auto-clears next cycle)
              R: bit0 = done, bit1 = busy
    word  1   W: n_spins     (9 bits, 1..256)
    word  2   W: n_steps     (16 bits)  SB iterations per restart
    word  3   W: n_restarts  (8 bits)   independent trajectories per solve
    word  4   W: dt          (Q2.14)
    word  5   W: c0          (Q4.12)    coupling scale; matrix has exactly one non-zero coupling value (every conflict gets the same −2208 penalty), so σ_J is
                                        degenerate and the formula isn't authoritative here. Treat c0 as an empirical knob to sweep, not a derived constant.
    word  6   W: delta       (Q2.14)    detuning
    word  7   W: a_step      (Q2.30)    pump increment per step -- note the format!
    word  8   W: seed        (32 bits)  PRNG seed for x/y initialisation
    word  9   W: load_target (0 = J, 1 = h)
    word 10   W: push port -- one Q2.14 value per write; burst with
                 FLAG_FIXED_ADDR. J is pushed as all 65,536 entries of the
                 symmetric matrix, row-major, including the zero diagonal.
                 h is 256 entries.
    word 11   R: cycles      (32 bits)  clock cycles from start to done
    word 12   R: best_energy (signed 32) diagnostic only, never scored
    word 15   R: N_SPINS     compile-time constant, for host build verification
    word 16   R: spins[31:0]  -- bit i = 1 means s_i = +1 means bid i accepted
    word 17   R: spins[63:32]
      ...
    word 23   R: spins[255:224]  (word 16 + k holds spins[32k+31:32k])

  Q2.14 values occupy bits[15:0] of the written word as two's complement; the
  upper 16 bits are ignored.

  Writing word 9 zeroes the push index; this is how every load begins, and there
  is no separate reset bit. Pushes beyond the last entry of the selected target
  are ignored.

  done stays set until the next start; busy is high from start until done.

  Word 12 is diagnostic only. The host recomputes revenue from the word 16-23
  bitmask against the auction's bid list and independently verifies that no lane
  is allocated twice. The spin bitmask, not the energy, is the scored output.

  Reads of unmapped words return 0.

=== THE FROZEN CODE YOU ARE WRITING AGAINST ===

The constants and `SBCore.__init__` below are already in the file. Your method
sees every signal listed as `self.<name>`. Do not redefine any of this.

```python
from amaranth.hdl import Cat, Elaboratable, Module, Mux, Signal, signed
from amaranth.lib.memory import Memory


N_SPINS = 256  # one spin per bid

FXP_W = 16      # interface word width: signed 16-bit
C0_FRAC = 12 
FXP_FRAC = 14   # ... in Q2.14 format
PUMP_FRAC = 30  # a_step and the pump accumulator: Q2.30 (word 7 only)

J_COUNT = N_SPINS * N_SPINS
H_COUNT = N_SPINS

CTRL, N_SPINS_REG, N_STEPS, N_RESTARTS = 0, 1, 2, 3
DT, C0, DELTA, A_STEP, SEED = 4, 5, 6, 7, 8
LOAD, PUSH = 9, 10
CYCLES, ENERGY, SPINS_0, SPINS_1, SPINS_2, SPINS_3, SPINS_4, SPINS_5, SPINS_6, SPINS_7, ID = 11, 12, 16, 17, 18, 19, 20, 21, 22, 23, 15


class SBCore(Elaboratable):
    """SB-Solver core

    Inputs:
    start        1 bit    pulse high 1 cycle to begin a solve
    n_spins      9 bits   active spins (1..256); higher indices are inactive
    n_steps      16 bits  dSB iterations per restart
    n_restarts   8 bits   independent trajectories per solve
    seed         32 bits  PRNG seed for x/y initialisation
    dt, delta             signed Q2.14
    c0                    signed Q4.12 -- wider range, see module docstring
    a_step       signed   Q2.30 -- finer format, see module docstring
    ld_target    1 bit    0 = J, 1 = h
    ld_index     17 bits  pre-increment write index, valid with ld_en
    ld_data      signed   Q2.14 value being pushed
    ld_en        1 bit    comb pulse: capture ld_data at ld_index

    Outputs:              
    done         1 bit    set when the solve finishes; clears on next start
    busy         1 bit    high from start until done
    spins        256 bits bit i = 1 means s_i = +1 means bid i accepted
    best_energy  signed   32 bits, lowest E across all restarts (diagnostic)
    cycles       32 bits  clock cycles from start to done
    """
    def __init__(self):
        # control
        self.start      = Signal()
        self.n_spins    = Signal(range(N_SPINS + 1))
        self.n_steps    = Signal(16)
        self.n_restarts = Signal(8)
        self.seed       = Signal(32)

        # dSB parameters
        self.dt     = Signal(signed(FXP_W))
        self.c0     = Signal(signed(FXP_W))
        self.delta  = Signal(signed(FXP_W))
        self.a_step = Signal(signed(32))      # Q2.30 -- the exception

        # matrix/vector load, driven by the wrapper's push port
        self.ld_target = Signal()
        self.ld_index  = Signal(17)
        self.ld_data   = Signal(signed(FXP_W))
        self.ld_en     = Signal()

        # outputs
        self.done        = Signal()
        self.busy        = Signal()
        self.spins       = Signal(N_SPINS)
        self.best_energy = Signal(signed(32))
        self.cycles      = Signal(32)
```

=== YOUR TASK ===

Implement `SBCore.elaborate(self, platform)` so that it realises the dSB
algorithm in the specification above.

Requirements:

1.  Return a `Module`. First line `m = Module()`, last line `return m`.
2.  Store the pushed J matrix and h vector. Use `amaranth.lib.memory.Memory`
    with `init=[]` so Yosys infers block RAM rather than flip-flops. Capture
    `self.ld_data` at `self.ld_index` whenever `self.ld_en` is high; `ld_en` is
    combinational and valid for exactly one cycle per push.
3.  Drive all five outputs: `self.done`, `self.busy`, `self.spins`,
    `self.best_energy`, `self.cycles`.
4.  `self.cycles` counts clock cycles from `start` to `done`.
5.  Run `self.n_restarts` independent trajectories of `self.n_steps` iterations
    each, and report the lowest-energy configuration found across all of them.
6.  Respect `self.n_spins`: spins at index >= n_spins are excluded from every
    coupling sum and from the energy, and read back as 0 in `self.spins`.
7.  Meet timing at 50 MHz on a Lattice ECP5-85F. The design must also complete
    synthesis and place-and-route within 3 hours.

Arithmetic notes:

-   `self.dt` and `self.delta` are Q2.14, `self.c0` is Q4.12, `self.a_step` is
    Q2.30. A product of Qa.m and Qb.n has m+n fractional bits -- shift right to
    requantise. Additions need no shift, but both operands must share a format.
-   Because dSB uses `sign(x_j)` and not `x_j`, the coupling sum
    `sum_j J_ij * sign(x_j)` is an add/subtract tree, not a multiply-accumulate.
-   The coupling accumulator must not overflow on a 256-term sum of Q2.14 values.

How you are measured: correctness of the returned allocation first, then
`self.cycles`. Wall-clock cost is `n_steps * n_restarts * (cycles per step)`, so
how many coupling terms you consume per cycle is the dominant design decision --
consuming one term per cycle is 256x slower than consuming a full row. J is
65,536 x 16 bits, about 27% of the device's block RAM. Logic, routing and block
RAM are all limited.

=== YOUR TOOL ===

You have one tool: a shell (bash) in an isolated Linux sandbox. It returns
everything your commands print, and their exit code when they fail.

-   Installed: Python 3.12 (`python3`) with amaranth 0.5.9 (including its
    simulator) and numpy 2.5.2, and `yosys` (with `synth_ecp5`).
    nextpnr is not installed, there is no network access, and you cannot
    install anything.
-   The sandbox starts empty: no project files are in it. Copy what you need from
    this message into your files.
-   Commands start in `/work`. Files you save there stay until you give your
    answer, then the sandbox is erased.
-   Limits per attempt: 30 tool calls, 900 seconds per call, 90 minutes of
    tool time in total. A tool call is one use of the tool, and one call can
    run several commands. Output longer than 20,000 characters is cut in
    the middle. Nothing you start keeps running after a call ends. After each
    call, the tool tells you how many calls and minutes you have left.
-   The auction instance used for scoring is not in the sandbox. Make up your own
    test problems if you want to test.

You decide whether and how to use it.

=== ATTEMPTS AND OUTPUT FORMAT ===

You have 5 attempts in this conversation. After each one, your design is built,
run on a real FPGA if the build succeeds, and you receive the measurements.

Replying without a tool call submits your reply as the final answer for the
current attempt. That reply must contain the complete method, beginning at
`    def elaborate(self, platform):` with four-space indentation, as a single
Python code block, with nothing else outside it. Extra imports go inside the
method, and only from `amaranth` or Python's `math` module.

Each reply you write can be at most 128,000 tokens long, thinking
included. The limit is per reply, not per attempt: every tool call ends a reply,
and you start a new one when its result comes back. If a reply reaches the
limit, it is cut off and you are asked to continue from where you stopped. This
happens at most once per attempt, and the continuation is still part of the same
attempt. If the continuation is also cut off, the attempt ends without an answer.

If a technical problem on our side stops an attempt (for example a network or
service outage), that try does not count as one of your attempts. It is
recorded, and the same message is sent to you again.
````

</details>

### Tool call 1

```bash
cd /work 2>/dev/null || mkdir -p /work && cd /work; python3 -c "import amaranth; print(amaranth.__version__)"; yosys -V; nproc; free -g | head -2
```

Output:

```text
0.5.9
Yosys 0.72+34 (git sha1 f91aacab1, Release, Clang /usr/bin/clang++ 21.1.8)
4
/tmp/.command: line 1: free: command not found
[29 tool calls and 89 minutes left]
```

### Tool call 2

```bash
cd /work && cat > sim_np.py << 'EOF'
import numpy as np
def make_inst(seed, n=256, items=32):
    rng = np.random.default_rng(seed)
    bundles = [rng.choice(items, size=rng.integers(1,4), replace=False) for _ in range(n)]
    v = np.array([rng.uniform(0.5,1.5)*len(b) for b in bundles]); v = v/v.max()*0.5
    conf = np.zeros((n,n),bool)
    for i in range(n):
        for j in range(i+1,n):
            if len(set(bundles[i])&set(bundles[j]))>0: conf[i,j]=conf[j,i]=True
    Jv = -2208/16384
    J = np.where(conf, Jv, 0.0)
    P = -4*Jv
    deg = conf.sum(1)
    h = v/2 - P/4*deg
    return J, h, bundles, v, conf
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
    s=np.sign(x); E=-0.5*s@J@s-h@s
    return s,E,np.array(flips)
J,h,b,v,conf=make_inst(1)
print("deg mean",conf.sum(1).mean(),"h range",h.min(),h.max())
for c0 in [0.05,0.2,0.5,1.0]:
  for dt in [0.1,0.5,1.0]:
    s,E,fl=dsb(J,h,1000,dt,c0,1.0,0)
    acc=s>0; valid=not (conf[np.ix_(acc,acc)]).any()
    print(f"c0={c0} dt={dt} E={E:.3f} rev={v[acc].sum():.3f} valid={valid} flips/step mean={fl.mean():.2f} first100={fl[:100].mean():.2f} last500={fl[500:].mean():.2f}")
EOF
python3 sim_np.py
```

Output:

```text
deg mean 32.59375 h range -8.916044564303364 -0.7594501203380859
c0=0.05 dt=0.1 E=-527.554 rev=3.015 valid=False flips/step mean=4.65 first100=7.17 last500=3.25
c0=0.05 dt=0.5 E=-519.879 rev=6.121 valid=False flips/step mean=24.41 first100=38.47 last500=16.09
c0=0.05 dt=1.0 E=-532.511 rev=3.120 valid=False flips/step mean=52.09 first100=96.72 last500=29.80
c0=0.2 dt=0.1 E=-532.586 rev=4.273 valid=False flips/step mean=4.61 first100=7.18 last500=3.02
c0=0.2 dt=0.5 E=-536.301 rev=3.676 valid=True flips/step mean=21.15 first100=38.01 last500=12.90
c0=0.2 dt=1.0 E=-536.716 rev=4.090 valid=True flips/step mean=47.52 first100=87.16 last500=24.04
c0=0.5 dt=0.1 E=-535.144 rev=3.058 valid=False flips/step mean=3.51 first100=6.25 last500=2.03
c0=0.5 dt=0.5 E=-536.347 rev=4.261 valid=False flips/step mean=16.31 first100=31.24 last500=9.42
c0=0.5 dt=1.0 E=-537.262 rev=4.637 valid=True flips/step mean=121.08 first100=146.99 last500=90.25
c0=1.0 dt=0.1 E=-536.808 rev=4.183 valid=True flips/step mean=2.69 first100=4.92 last500=1.46
c0=1.0 dt=0.5 E=-536.618 rev=4.532 valid=False flips/step mean=13.69 first100=29.72 last500=6.30
c0=1.0 dt=1.0 E=-536.929 rev=4.304 valid=True flips/step mean=119.14 first100=215.70 last500=84.26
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
echo ok
```

Output:

```text
ok
[27 tool calls and 89 minutes left]
```

### Tool call 4

```bash
cd /work && cat > elab.py << 'EOF'
    def elaborate(self, platform):
        m = Module()
        from amaranth.hdl import Const, unsigned, Array

        N = N_SPINS
        P = 32 if N >= 32 else N          # update lanes
        NCH = N // P                      # chunks per sweep
        KB = max(1, (NCH - 1).bit_length())
        LB = max(1, (P - 1).bit_length())
        JB = max(1, (N - 1).bit_length())
        W = FXP_W
        ROWW = N * W
        DEPTH = 2 * N                     # rows 0..N-1 = J, row N = h, row 2N-1 = zero
        AB = (DEPTH - 1).bit_length()
        HROW = N
        ZROW = DEPTH - 1
        FW = 26                           # field accumulator, Q11.14
        XF = 24                           # x / u fractional bits
        XW = XF + 3
        UW = XF + 4
        MW = 35                           # M1/M2 Q6.29
        ONE = 1 << XF

        def sat(v, width):
            vw = len(v)
            if vw <= width:
                return v
            hi = v[width - 1:]
            ok = (hi == 0) | (hi == (1 << (vw - width + 1)) - 1)
            return Mux(ok, v[0:width],
                       Mux(v[-1], Const(1 << (width - 1), width), Const((1 << (width - 1)) - 1, width)))

        # ------------------------------------------------------------------ J / h storage
        jmem = Memory(shape=unsigned(ROWW), depth=DEPTH, init=[])
        m.submodules.jmem = jmem
        jwr = jmem.write_port()
        jrd = jmem.read_port()
        col = self.ld_index[0:JB]
        row = self.ld_index[JB:2 * JB]
        rowbuf = Signal(ROWW - W)
        for c in range(N - 1):
            with m.If(self.ld_en & (col == c)):
                m.d.sync += rowbuf[c * W:(c + 1) * W].eq(self.ld_data)
        in_rng = Mux(self.ld_target, self.ld_index < H_COUNT, self.ld_index < J_COUNT)
        m.d.comb += [
            jwr.addr.eq(Mux(self.ld_target, HROW, row)),
            jwr.data.eq(Cat(rowbuf, self.ld_data)),
            jwr.en.eq(self.ld_en & (col == N - 1) & in_rng),
        ]

        # ------------------------------------------------------------------ row-update pipeline
        pk_v = Signal(); pk_j = Signal(AB); pk_m = Signal(); pk_1x = Signal()
        f1_v = Signal(); f1_m = Signal(); f1_1x = Signal()
        f2_v = Signal(); f2_m = Signal(); f2_1x = Signal()
        m.d.comb += jrd.addr.eq(Mux(pk_v, pk_j, ZROW))
        m.d.sync += [f1_v.eq(pk_v), f1_m.eq(pk_m & pk_v), f1_1x.eq(pk_1x),
                     f2_v.eq(f1_v), f2_m.eq(f1_m), f2_1x.eq(f1_1x)]
        data_r = Signal(ROWW)
        m.d.sync += data_r.eq(jrd.data)
        f_clear = Signal()
        F = []
        for i in range(N):
            Fi = Signal(signed(FW), name=f"F{i}")
            F.append(Fi)
            jv = data_r[i * W:(i + 1) * W].as_signed()
            op = Signal(signed(FW), name=f"op{i}")
            m.d.comb += op.eq(Mux(f2_1x, jv, jv << 1))
            opx = Signal(FW, name=f"opx{i}")
            m.d.comb += opx.eq(op.as_unsigned() ^ f2_m.replicate(FW))
            ssum = Cat(Const(1, 1), Fi.as_unsigned()) + Cat(f2_m, opx)
            with m.If(f_clear):
                m.d.sync += Fi.eq(0)
            with m.Else():
                m.d.sync += Fi.eq(ssum[1:FW + 1])

        # ------------------------------------------------------------------ control registers
        actv = Signal(N)
        Cn = Signal(range(NCH + 1))
        n_eff = Signal(range(N + 1))
        m.d.comb += n_eff.eq(Mux(self.n_spins > N, N, self.n_spins))

        iss_v = Signal(); iss_k = Signal(KB); iss_e = Signal()
        s0_v = Signal(); s0_k = Signal(KB); s0_e = Signal()
        s1_v = Signal(); s1_k = Signal(KB); s1_e = Signal()
        s2_v = Signal(); s2_k = Signal(KB); s2_e = Signal()
        m.d.sync += [s0_v.eq(iss_v), s0_k.eq(iss_k), s0_e.eq(iss_e),
                     s1_v.eq(s0_v), s1_k.eq(s0_k), s1_e.eq(s0_e),
                     s2_v.eq(s1_v), s2_k.eq(s1_k), s2_e.eq(s1_e)]
        M1 = Signal(signed(MW)); M2 = Signal(signed(MW))

        iw_v = Signal(); iw_j = Signal(JB); iw_x = Signal(signed(XW)); iw_y = Signal(signed(16))
        K1_18 = Signal(signed(18))
        iw_u = Signal(signed(UW))
        m.d.comb += iw_u.eq((K1_18 * iw_y) >> 4)

        push_mask = Signal(P); push_sgn = Signal(P)
        e_terms = []
        sp_lane = []
        for l in range(P):
            lm = Memory(shape=unsigned(XW + UW), depth=NCH, init=[])
            m.submodules[f"lm{l}"] = lm
            lr = lm.read_port(domain="comb")
            lw = lm.write_port()
            m.d.comb += lr.addr.eq(iss_k)
            Fsel = Array([F[k * P + l] for k in range(NCH)])[iss_k]
            asel = Array([actv[k * P + l] for k in range(NCH)])[iss_k]
            # S0
            s0_F = Signal(signed(FW), name=f"s0_F{l}")
            s0_F18 = Signal(signed(18), name=f"s0_F18_{l}")
            s0_x = Signal(signed(XW), name=f"s0_x{l}")
            s0_u = Signal(signed(UW), name=f"s0_u{l}")
            s0_a = Signal(name=f"s0_a{l}")
            fsel_s = Signal(signed(FW), name=f"fsel{l}")
            m.d.comb += fsel_s.eq(Fsel)
            fs = fsel_s >> 3
            m.d.sync += [s0_F.eq(fsel_s), s0_F18.eq(sat(fs, 18)),
                         s0_x.eq(lr.data[0:XW]), s0_u.eq(lr.data[XW:XW + UW]), s0_a.eq(asel)]
            # S1 : multipliers
            s1_p1 = Signal(signed(MW + 18), name=f"s1_p1_{l}")
            s1_p2 = Signal(signed(MW + 18), name=f"s1_p2_{l}")
            s1_xu = Signal(signed(XW + 2), name=f"s1_xu{l}")
            s1_u = Signal(signed(UW), name=f"s1_u{l}")
            s1_xs = Signal(name=f"s1_xs{l}")
            s1_a = Signal(name=f"s1_a{l}")
            s1_en = Signal(signed(FW + 1), name=f"s1_en{l}")
            xq = s0_x[XF - 16:XF + 2].as_signed()
            m.d.sync += [s1_p1.eq(M1 * xq), s1_p2.eq(M2 * s0_F18),
                         s1_xu.eq(s0_x + s0_u), s1_u.eq(s0_u), s1_xs.eq(s0_x[-1]), s1_a.eq(s0_a),
                         s1_en.eq(Mux(s0_a, Mux(s0_x[-1], -s0_F, s0_F), 0))]
            e_terms.append(s1_en)
            sp_lane.append(~s1_xs & s1_a)
            # S2 : momentum / position
            d = (s1_p2 >> 16) - (s1_p1 >> 21)
            s2_un = Signal(signed(40), name=f"s2_un{l}")
            s2_xn = Signal(signed(40), name=f"s2_xn{l}")
            s2_xs = Signal(name=f"s2_xs{l}")
            s2_a = Signal(name=f"s2_a{l}")
            m.d.sync += [s2_un.eq(s1_u + d), s2_xn.eq(s1_xu + d), s2_xs.eq(s1_xs), s2_a.eq(s1_a)]
            # S3 : wall, write-back, flip detect
            hi = s2_xn > ONE
            lo = s2_xn < -ONE
            x_out = Signal(signed(XW), name=f"x_out{l}")
            u_out = Signal(signed(UW), name=f"u_out{l}")
            m.d.comb += [x_out.eq(Mux(hi, ONE, Mux(lo, -ONE, s2_xn))),
                         u_out.eq(Mux(hi | lo, 0, s2_un))]
            newneg = x_out[-1]
            m.d.comb += [push_mask[l].eq(s2_a & (newneg != s2_xs)), push_sgn[l].eq(newneg)]
            with m.If(iw_v & (iw_j[0:LB] == l)):
                m.d.comb += [lw.addr.eq(iw_j[LB:]), lw.data.eq(Cat(iw_x, iw_u)), lw.en.eq(1)]
            with m.Else():
                m.d.comb += [lw.addr.eq(s2_k), lw.data.eq(Cat(x_out, u_out)),
                             lw.en.eq(s2_v & ~s2_e & s2_a)]

        sp_cur = Signal(N)
        for k in range(NCH):
            with m.If(s1_v & s1_e & (s1_k == k)):
                m.d.sync += sp_cur[k * P:(k + 1) * P].eq(Cat(*sp_lane))

        # ------------------------------------------------------------------ energy reduction tree
        level = e_terms
        lvalid = s1_v & s1_e
        stg = 0
        while len(level) > 1:
            for _ in range(2):
                if len(level) > 1:
                    nl = [level[a] + level[a + 1] for a in range(0, len(level) - 1, 2)]
                    if len(level) % 2:
                        nl.append(level[-1])
                    level = nl
            regs = []
            for q, v in enumerate(level):
                r = Signal(v.shape(), name=f"et{stg}_{q}")
                m.d.sync += r.eq(v)
                regs.append(r)
            vr = Signal(name=f"etv{stg}")
            m.d.sync += vr.eq(lvalid)
            level, lvalid = regs, vr
            stg += 1
        E2 = Signal(signed(36))
        E2_clr = Signal()
        with m.If(E2_clr):
            m.d.sync += E2.eq(0)
        with m.Elif(lvalid):
            m.d.sync += E2.eq(E2 + level[0])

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

        fsm_pk_v = Signal(); fsm_pk_j = Signal(AB); fsm_pk_m = Signal()
        m.d.comb += [
            pk_v.eq(fsm_pk_v | do_pick),
            pk_j.eq(Mux(do_pick, Cat(bidx, cur_k), fsm_pk_j)),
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
        S_IDLE, S_SETUP, S_MUL, S_MULST, S_ICLR, S_ISP, S_IWAIT, S_STEP, S_FH, S_FHW, S_FE, S_FEW, S_FCMP = range(13)
        state = Signal(4)
        cnt = Signal(4)
        jcnt = Signal(range(N + 1))
        iss_cnt = Signal(range(NCH + 1))
        sc = Signal(16)
        rs = Signal(8)
        first = Signal()
        bestE = Signal(signed(36))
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
            step_done.eq((iss_cnt == Cn) & ~s0_v & ~s1_v & ~s2_v & q_empty & ~cur_v & ~f1_v & ~f2_v),
            last.eq((sc + 1) >= self.n_steps),
        ]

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
                        m.d.sync += M2.eq(sat(mul_acc >> 25, MW))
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
                m.d.comb += [f_clear.eq(1), fsm_pk_v.eq(1), fsm_pk_j.eq(HROW), fsm_pk_m.eq(0)]
                m.d.sync += [m1acc.eq(m10 << 16), jcnt.eq(0), cnt.eq(0)]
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
                m.d.sync += cnt.eq(cnt + 1)
                with m.If(cnt == 2):
                    m.d.sync += [iss_cnt.eq(0), sc.eq(0), M1.eq(M1_0)]
                    with m.If(self.n_steps == 0):
                        m.d.sync += state.eq(S_FH)
                    with m.Else():
                        m.d.sync += state.eq(S_STEP)
            with m.Case(S_STEP):
                m.d.comb += [
                    pick_en.eq((iss_cnt + 3) >= Cn),
                    iss_v.eq((iss_cnt < Cn) | (step_done & ~last & (Cn != 0))),
                    iss_k.eq(Mux(iss_cnt < Cn, iss_cnt, 0)),
                ]
                with m.If(step_done):
                    m.d.sync += [iss_cnt.eq(1), sc.eq(sc + 1), m1acc.eq(m1acc - dm), M1.eq(M1_next)]
                    with m.If(last):
                        m.d.sync += [state.eq(S_FH), iss_cnt.eq(0)]
                with m.Elif(iss_cnt < Cn):
                    m.d.sync += iss_cnt.eq(iss_cnt + 1)
            with m.Case(S_FH):
                m.d.comb += [fsm_pk_v.eq(1), fsm_pk_j.eq(HROW), fsm_pk_m.eq(0)]
                m.d.sync += [cnt.eq(0), state.eq(S_FHW)]
            with m.Case(S_FHW):
                m.d.sync += cnt.eq(cnt + 1)
                with m.If(cnt == 1):
                    m.d.sync += [iss_cnt.eq(0), state.eq(Mux(Cn == 0, S_FEW, S_FE)), cnt.eq(0)]
                m.d.comb += E2_clr.eq(1)
            with m.Case(S_FE):
                m.d.comb += [iss_v.eq(1), iss_k.eq(iss_cnt), iss_e.eq(1)]
                m.d.sync += iss_cnt.eq(iss_cnt + 1)
                with m.If(iss_cnt == Cn - 1):
                    m.d.sync += [state.eq(S_FEW), cnt.eq(0)]
            with m.Case(S_FEW):
                m.d.sync += cnt.eq(cnt + 1)
                with m.If(cnt == 9):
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

        with m.If(self.start):
            m.d.sync += [
                state.eq(S_SETUP), mul_idx.eq(0), busy.eq(1), done.eq(0), cyc.eq(0),
                prng.eq(Mux(self.seed == 0, 0x2545F491, self.seed)),
                actv.eq(Cat(*[n_eff > i for i in range(N)])),
                Cn.eq((n_eff + (P - 1)) >> LB),
                rs.eq(0), first.eq(1), bestE.eq(0), best_sp.eq(0),
                q_wp.eq(0), q_rp.eq(0), q_cnt.eq(0), cur_v.eq(0),
            ]
        return m
EOF
cat header.py elab.py > sbcore.py && NSP=64 python3 -c "
import sbcore
from amaranth.back import rtlil
d=sbcore.SBCore()
t=rtlil.convert(d, ports=[d.start,d.n_spins,d.n_steps,d.n_restarts,d.seed,d.dt,d.c0,d.delta,d.a_step,d.ld_target,d.ld_index,d.ld_data,d.ld_en,d.done,d.busy,d.spins,d.best_energy,d.cycles])
print(len(t))
"
```

Output:

```text
1294290
[26 tool calls and 89 minutes left]
```

### Tool call 5

```bash
cd /work && cat > model.py << 'EOF'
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
    J = [[int(v) for v in r] for r in J]; h = [int(v) for v in h]
    flips_tot = 0
    for r in range(max(1, n_restarts)):
        m1acc = m10 << 16
        F = list(h)
        x = [0] * N; u = [0] * N
        for j in range(n):
            x0 = small(prng & 0xFFF); y0 = small((prng >> 16) & 0xFFF)
            prng = xs(prng)
            x[j] = x0 << 10
            u[j] = wrap((K1_18 * y0) >> 4, UW)
            s = -1 if x0 < 0 else 1
            Jr = J[j]
            for i in range(N): F[i] = wrap(F[i] + Jr[i] * s, FW)
        for t in range(n_steps):
            M1 = sat(m1acc >> 43, 35)
            nx = list(x); nu = list(u)
            for i in range(n):
                F18 = sat(F[i] >> 3, 18)
                xq = x[i] >> 8
                d = ((M2 * F18) >> 16) - ((M1 * xq) >> 21)
                un = wrap(u[i] + d, 40); xn = wrap(x[i] + u[i] + d, 40)
                if xn > ONE: nx[i] = ONE; nu[i] = 0
                elif xn < -ONE: nx[i] = -ONE; nu[i] = 0
                else: nx[i] = xn; nu[i] = wrap(un, UW)
            for i in range(n):
                if (nx[i] < 0) != (x[i] < 0):
                    flips_tot += 1
                    s = -1 if nx[i] < 0 else 1
                    Jr = J[i]
                    for k in range(N): F[k] = wrap(F[k] + 2 * Jr[k] * s, FW)
            x, u = nx, nu
            m1acc -= dm
        E2 = 0
        for i in range(n):
            s = -1 if x[i] < 0 else 1
            E2 += s * (F[i] + h[i])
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
from model import *
from amaranth.sim import Simulator
N = sbcore.N_SPINS
n = int(os.environ.get("NACT", N)); steps = int(os.environ.get("STEPS", 30)); rest = int(os.environ.get("REST", 2))
J, h, conf, v = make_inst(3, N, 16)
dt, c0, delta = 8192, 2048, 16384
a_step = (1 << 30) // max(1, steps)
seed = 12345
dut = sbcore.SBCore()
res = {}
async def tb(ctx):
    ctx.set(dut.ld_target, 0)
    for idx in range(N * N):
        ctx.set(dut.ld_index, idx); ctx.set(dut.ld_data, int(J.flat[idx])); ctx.set(dut.ld_en, 1)
        await ctx.tick()
    ctx.set(dut.ld_target, 1)
    for idx in range(N):
        ctx.set(dut.ld_index, idx); ctx.set(dut.ld_data, int(h[idx])); ctx.set(dut.ld_en, 1)
        await ctx.tick()
    ctx.set(dut.ld_en, 0)
    for s, val in [(dut.n_spins, n), (dut.n_steps, steps), (dut.n_restarts, rest), (dut.seed, seed),
                   (dut.dt, dt), (dut.c0, c0), (dut.delta, delta), (dut.a_step, a_step)]:
        ctx.set(s, val)
    ctx.set(dut.start, 1); await ctx.tick(); ctx.set(dut.start, 0)
    t0 = time.time()
    for c in range(200000):
        await ctx.tick()
        if ctx.get(dut.done): break
    res['cycles'] = ctx.get(dut.cycles); res['E'] = ctx.get(dut.best_energy); res['sp'] = ctx.get(dut.spins)
    res['simt'] = time.time() - t0
sim = Simulator(dut); sim.add_clock(1e-8); sim.add_testbench(tb)
t0 = time.time(); sim.run(); print("sim wall", time.time() - t0)
st = {}
Em, spm = model(J.tolist(), h.tolist(), n, steps, rest, seed, dt, c0, delta, a_step, N, st)
print("HW   E", res['E'], "sp", hex(res['sp']), "cycles", res['cycles'])
print("MOD  E", Em, "sp", hex(spm), "flips", st['flips'])
print("recomputed E(hw spins)", energy(J.tolist(), h.tolist(), res['sp'], n))
print("match", res['E'] == Em and res['sp'] == spm)
EOF
NSP=64 timeout 800 python3 tb.py
```

Output:

```text
sim wall 6.658511400222778
HW   E -98341 sp 0x8698973af5285073 cycles 1071
MOD  E -98341 sp 0x8698973af5285073 flips 368
recomputed E(hw spins) -98341
match True
[25 tool calls and 89 minutes left]
```

### Tool call 6

```bash
cd /work && cat > gen.py << 'EOF'
import sbcore
from amaranth.back import rtlil
d=sbcore.SBCore()
t=rtlil.convert(d, name="top", ports=[d.start,d.n_spins,d.n_steps,d.n_restarts,d.seed,d.dt,d.c0,d.delta,d.a_step,d.ld_target,d.ld_index,d.ld_data,d.ld_en,d.done,d.busy,d.spins,d.best_energy,d.cycles])
open("top.il","w").write(t)
EOF
cat > tb256.py << 'EOF'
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
n = int(os.environ.get("NACT", N)); steps = int(os.environ.get("STEPS", 20)); rest = int(os.environ.get("REST", 1))
J, h, conf, v = make_inst(5, N, 32)
dt, c0, delta = int(os.environ.get("DT", 8192)), int(os.environ.get("C0", 1024)), 16384
a_step = (1 << 30) // max(1, steps)
seed = 777
dut = sbcore.SBCore()
res = {}
async def tb(ctx):
    jm = MEMS[0]
    for r in range(N):
        val = 0
        for c in range(N): val |= (int(J[r, c]) & 0xFFFF) << (16 * c)
        ctx.set(jm.data[r], val)
    val = 0
    for c in range(N): val |= (int(h[c]) & 0xFFFF) << (16 * c)
    ctx.set(jm.data[N], val)
    for s, vv in [(dut.n_spins, n), (dut.n_steps, steps), (dut.n_restarts, rest), (dut.seed, seed),
                   (dut.dt, dt), (dut.c0, c0), (dut.delta, delta), (dut.a_step, a_step)]:
        ctx.set(s, vv)
    ctx.set(dut.start, 1); await ctx.tick(); ctx.set(dut.start, 0)
    for c in range(200000):
        await ctx.tick()
        if ctx.get(dut.done): break
    res['cycles'] = ctx.get(dut.cycles); res['E'] = ctx.get(dut.best_energy); res['sp'] = ctx.get(dut.spins)
sim = Simulator(dut); sim.add_clock(1e-8); sim.add_testbench(tb)
t0 = time.time(); sim.run(); print("sim wall", time.time() - t0)
st = {}
Em, spm = model(J.tolist(), h.tolist(), n, steps, rest, seed, dt, c0, delta, a_step, N, st)
print("HW   E", res['E'], "sp", hex(res['sp']), "cycles", res['cycles'])
print("MOD  E", Em, "sp", hex(spm), "flips", st['flips'])
print("recomputed E(hw spins)", energy(J.tolist(), h.tolist(), res['sp'], n))
print("match", res['E'] == Em and res['sp'] == spm)
EOF
(NSP=64 NACT=50 STEPS=60 REST=3 timeout 600 python3 tb.py > t64b.log 2>&1 &)
(NSP=256 NACT=256 STEPS=15 REST=1 timeout 800 python3 tb256.py > t256.log 2>&1 &)
python3 gen.py && ls -la top.il && (timeout 840 yosys -q -p "read_rtlil top.il; synth_ecp5 -top top; tee -o stat.txt stat" > yosys.log 2>&1; echo "yosys exit $?") ; tail -5 yosys.log; grep -E "DP16KD|MULT18|LUT4|TRELLIS_FF|CCU2C|DPR16|PFUMX|L6MUX|cells" stat.txt | head -20; cat t64b.log; cat t256.log
```

<details>
<summary>Output (22 lines, click to open)</summary>

```text
-rw-r--r-- 1 1000 1000 4131834 Dec 22 04:18 top.il
yosys exit 0
    73094 cells
     8488   CCU2C
      114   DP16KD
      883   L6MUX21
    24361   LUT4
      129   MULT18X18D
     2681   PFUMX
      448   TRELLIS_DPR16X4
    35990   TRELLIS_FF
sim wall 13.206639766693115
HW   E -62960 sp 0x2416d112a3ba2 cycles 2460
MOD  E -62960 sp 0x2416d112a3ba2 flips 1000
recomputed E(hw spins) -62960
match True
sim wall 7.032792568206787
HW   E -387742 sp 0x434748cd1ab7523c1e719a9808c816886d3c0c944f24999af835cc8384dbaeca cycles 1009
MOD  E -387742 sp 0x434748cd1ab7523c1e719a9808c816886d3c0c944f24999af835cc8384dbaeca flips 451
recomputed E(hw spins) -387742
match True
[24 tool calls and 88 minutes left]
```

</details>

### Tool call 7

```bash
cd /work && python3 - << 'EOF'
s = open("elab.py").read()
# 1. register load inputs
s = s.replace("""        col = self.ld_index[0:JB]
        row = self.ld_index[JB:2 * JB]""", """        ld_en = Signal(); ld_idx = Signal(17); ld_dat = Signal(W); ld_tgt = Signal()
        m.d.sync += [ld_en.eq(self.ld_en), ld_idx.eq(self.ld_index), ld_dat.eq(self.ld_data),
                     ld_tgt.eq(self.ld_target)]
        col = ld_idx[0:JB]
        row = ld_idx[JB:2 * JB]""")
s = s.replace("""            with m.If(self.ld_en & (col == c)):
                m.d.sync += rowbuf[c * W:(c + 1) * W].eq(self.ld_data)
        in_rng = Mux(self.ld_target, self.ld_index < H_COUNT, self.ld_index < J_COUNT)
        m.d.comb += [
            jwr.addr.eq(Mux(self.ld_target, HROW, row)),
            jwr.data.eq(Cat(rowbuf, self.ld_data)),
            jwr.en.eq(self.ld_en & (col == N - 1) & in_rng),""", """            with m.If(ld_en & (col == c)):
                m.d.sync += rowbuf[c * W:(c + 1) * W].eq(ld_dat)
        in_rng = Mux(ld_tgt, ld_idx < H_COUNT, ld_idx < J_COUNT)
        m.d.comb += [
            jwr.addr.eq(Mux(ld_tgt, HROW, row)),
            jwr.data.eq(Cat(rowbuf, ld_dat)),
            jwr.en.eq(ld_en & (col == N - 1) & in_rng),""")
# 2. registered clear
s = s.replace("""            with m.If(f_clear):
                m.d.sync += Fi.eq(0)""", """            with m.If(f_clear_r):
                m.d.sync += Fi.eq(0)""")
s = s.replace("""        f_clear = Signal()
        F = []""", """        f_clear = Signal()
        f_clear_r = Signal()
        m.d.sync += f_clear_r.eq(f_clear)
        F = []""")
# 3. newneg directly from sign of unclamped x
s = s.replace("newneg = x_out[-1]", "newneg = s2_xn[-1]")
# 4. kreg
s = s.replace("""        iss_v = Signal(); iss_k = Signal(KB); iss_e = Signal()""",
"""        iss_v = Signal(); iss_k = Signal(KB); iss_e = Signal()
        kreg = Signal(KB)
        m.d.comb += iss_k.eq(kreg)""")
s = s.replace("""                    iss_v.eq((iss_cnt < Cn) | (step_done & ~last & (Cn != 0))),
                    iss_k.eq(Mux(iss_cnt < Cn, iss_cnt, 0)),
                ]""", """                    iss_v.eq((iss_cnt < Cn) | (step_done & ~last & (Cn != 0))),
                ]""")
s = s.replace("""                m.d.comb += [iss_v.eq(1), iss_k.eq(iss_cnt), iss_e.eq(1)]""",
              """                m.d.comb += [iss_v.eq(1), iss_e.eq(1)]""")
s = s.replace("""        with m.If(self.start):
            m.d.sync += [""", """        with m.If(iss_v):
            m.d.sync += kreg.eq(Mux(kreg == Cn - 1, 0, kreg + 1))

        with m.If(self.start):
            m.d.sync += [
                kreg.eq(0),""")
open("elab.py", "w").write(s)
EOF
grep -n "kreg\|f_clear_r\|newneg\|ld_en" elab.py | head -30; cat header.py elab.py > sbcore.py
(NSP=64 NACT=50 STEPS=60 REST=3 timeout 600 python3 tb.py > t64b.log 2>&1 &)
(NSP=64 NACT=64 STEPS=40 REST=2 timeout 600 python3 tb.py > t64a.log 2>&1 &)
NSP=256 STEPS=60 DT=1638 C0=2048 timeout 800 python3 tb256.py; cat t64a.log t64b.log
```

<details>
<summary>Output (19 lines, click to open)</summary>

```text
38:        ld_en = Signal(); ld_idx = Signal(17); ld_dat = Signal(W); ld_tgt = Signal()
39:        m.d.sync += [ld_en.eq(self.ld_en), ld_idx.eq(self.ld_index), ld_dat.eq(self.ld_data),
45:            with m.If(ld_en & (col == c)):
51:            jwr.en.eq(ld_en & (col == N - 1) & in_rng),
64:        f_clear_r = Signal()
65:        m.d.sync += f_clear_r.eq(f_clear)
76:            with m.If(f_clear_r):
88:        kreg = Signal(KB)
89:        m.d.comb += iss_k.eq(kreg)
153:            newneg = s2_xn[-1]
154:            m.d.comb += [push_mask[l].eq(s2_a & (newneg != s2_xs)), push_sgn[l].eq(newneg)]
385:            m.d.sync += kreg.eq(Mux(kreg == Cn - 1, 0, kreg + 1))
389:                kreg.eq(0),
sim wall 4.050711631774902
HW   E -579464 sp 0x814bd239106e90f279789219380c41ac001028016a66890fd04a8b251aa09f98 cycles 1221
MOD  E -579464 sp 0x814bd239106e90f279789219380c41ac001028016a66890fd04a8b251aa09f98 flips 190
recomputed E(hw spins) -579464
match True
[23 tool calls and 88 minutes left]
```

</details>

### Tool call 8

```bash
cd /work && cat t64a.log t64b.log && cat > skipstat.py << 'EOF'
import numpy as np, sys
from model import *
def run(J, h, n, n_steps, seed, dt, c0, delta, a_step, N, P=32):
    XF = 24; ONE = 1 << XF; UW = 28; FW = 26
    K1 = wrap(delta * dt, 32); K = wrap(K1 * dt, 48)
    M2 = sat(K * c0 >> 25, 35); m10 = wrap(K * delta, 64); dm = wrap(K * a_step, 80)
    K1_18 = wrap(K1 >> 14, 18)
    prng = seed
    J = np.array(J, dtype=np.int64); h = np.array(h, dtype=np.int64)
    m1acc = m10 << 16
    F = h.copy(); x = np.zeros(N, dtype=np.int64); u = np.zeros(N, dtype=np.int64)
    for j in range(n):
        x0 = small(prng & 0xFFF); y0 = small((prng >> 16) & 0xFFF); prng = xs(prng)
        x[j] = x0 << 10; u[j] = wrap((K1_18 * y0) >> 4, UW)
        F += J[j] * (-1 if x0 < 0 else 1)
    st = np.zeros(N, bool); dirty = np.ones(N, bool)
    chunks_used = []; flips = []; frozen_at = None
    for t in range(n_steps):
        M1 = sat(m1acc >> 43, 35)
        need = ~(st & ~dirty)
        cneed = [need[k*P:(k+1)*P][:max(0,min(P,n-k*P))].any() for k in range(N//P)]
        chunks_used.append(sum(cneed))
        if frozen_at is None and sum(cneed) == 0: frozen_at = t
        nx = x.copy(); nu = u.copy()
        for i in range(n):
            F18 = sat(int(F[i]) >> 3, 18); xq = int(x[i]) >> 8
            d = ((M2 * F18) >> 16) - ((M1 * xq) >> 21)
            un = u[i] + d; xn = x[i] + u[i] + d
            if xn > ONE: nx[i] = ONE; nu[i] = 0
            elif xn < -ONE: nx[i] = -ONE; nu[i] = 0
            else: nx[i] = xn; nu[i] = un
            noop = (nx[i] == x[i]) and (nu[i] == 0) and (u[i] == 0) and abs(x[i]) == ONE
            if not need[i]: assert noop, (t, i)
            st[i] = noop
        dirty[:] = False
        fl = 0
        for i in range(n):
            if (nx[i] < 0) != (x[i] < 0):
                fl += 1
                F += 2 * J[i] * (-1 if nx[i] < 0 else 1); dirty |= (J[i] != 0)
        flips.append(fl)
        x, u = nx, nu; m1acc -= dm
    return np.array(chunks_used), np.array(flips), frozen_at
N = 256
J, h, conf, v = make_inst(5, N, 32)
steps = int(sys.argv[1]) if len(sys.argv) > 1 else 300
for dt in [1638, 8192, 16384, 20480]:
    for c0 in [512, 2048, 8192]:
        cu, fl, fz = run(J, h, N, steps, 777, dt, c0, 16384, (1 << 30) // steps, N)
        est_now = np.sum(np.maximum(11, 8 + 4 + fl)) 
        print(f"dt={dt/16384:.2f} c0={c0/4096:.3f}: flips/step={fl.mean():.2f} chunks/step={cu.mean():.2f} frozen_at={fz} "
              f"zero-flip steps={np.mean(fl==0):.2f}")
EOF
timeout 600 python3 skipstat.py 300
```

Output:

```text
dt=0.10 c0=0.125: flips/step=6.24 chunks/step=8.00 frozen_at=None zero-flip steps=0.00
dt=0.10 c0=0.500: flips/step=6.62 chunks/step=8.00 frozen_at=None zero-flip steps=0.00
dt=0.10 c0=2.000: flips/step=6.16 chunks/step=8.00 frozen_at=None zero-flip steps=0.02
dt=0.50 c0=0.125: flips/step=36.69 chunks/step=8.00 frozen_at=None zero-flip steps=0.00
dt=0.50 c0=0.500: flips/step=34.66 chunks/step=8.00 frozen_at=None zero-flip steps=0.00
dt=0.50 c0=2.000: flips/step=42.04 chunks/step=8.00 frozen_at=None zero-flip steps=0.00
dt=1.00 c0=0.125: flips/step=71.14 chunks/step=8.00 frozen_at=None zero-flip steps=0.00
dt=1.00 c0=0.500: flips/step=74.84 chunks/step=8.00 frozen_at=None zero-flip steps=0.00
dt=1.00 c0=2.000: flips/step=251.50 chunks/step=8.00 frozen_at=None zero-flip steps=0.00
dt=1.25 c0=0.125: flips/step=85.76 chunks/step=8.00 frozen_at=None zero-flip steps=0.00
dt=1.25 c0=0.500: flips/step=148.14 chunks/step=8.00 frozen_at=None zero-flip steps=0.00
dt=1.25 c0=2.000: flips/step=254.62 chunks/step=8.00 frozen_at=None zero-flip steps=0.00
[22 tool calls and 88 minutes left]
```

### Tool call 9

```bash
cd /work && cat header.py elab.py > sbcore.py && (NSP=64 NACT=50 STEPS=60 REST=3 timeout 600 python3 tb.py > t64b.log 2>&1 &) ; (NSP=64 NACT=64 STEPS=40 REST=2 timeout 600 python3 tb.py > t64a.log 2>&1 &) ; python3 gen.py && time (timeout 840 yosys -q -p "read_rtlil top.il; synth_ecp5 -top top; tee -o stat.txt stat" > yosys.log 2>&1); grep -E "DP16KD|MULT18|LUT4|TRELLIS_FF|CCU2C|DPR16|PFUMX|L6MUX|cells" stat.txt | head -20; sleep 1; cat t64a.log t64b.log
```

<details>
<summary>Output (24 lines, click to open)</summary>

```text

real	0m50.353s
user	0m56.165s
sys	0m2.057s
    66509 cells
     8488   CCU2C
      114   DP16KD
       56   L6MUX21
    20994   LUT4
      129   MULT18X18D
      251   PFUMX
      448   TRELLIS_DPR16X4
    36029   TRELLIS_FF
sim wall 6.6839704513549805
HW   E -89897 sp 0x9e987e2fb98404d cycles 1337
MOD  E -89897 sp 0x9e987e2fb98404d flips 515
recomputed E(hw spins) -89897
match True
sim wall 11.411490201950073
HW   E -62960 sp 0x2416d112a3ba2 cycles 2460
MOD  E -62960 sp 0x2416d112a3ba2 flips 1000
recomputed E(hw spins) -62960
match True
[21 tool calls and 87 minutes left]
```

</details>

### Tool call 10

```bash
cd /work && python3 - << 'EOF'
import re
s = open("elab.py").read()
# make datapath registers reset-less
for pat in ['rowbuf = Signal(ROWW - W)', 'data_r = Signal(ROWW)']:
    s = s.replace(pat, pat[:-1] + ', reset_less=True)')
s = s.replace('Fi = Signal(signed(FW), name=f"F{i}")', 'Fi = Signal(signed(FW), name=f"F{i}", reset_less=True)')
# lane regs: any Signal(... name=f"s0_/s1_/s2_ ...") inside lane loop
s = re.sub(r'(Signal\([^\n]*?name=f"(?:s0_|s1_|s2_|et)[^"]*")\)', r'\1, reset_less=True)', s)
s = s.replace('r = Signal(v.shape(), name=f"et{stg}_{q}")', 'r = Signal(v.shape(), name=f"et{stg}_{q}", reset_less=True)')
open("elab.py", "w").write(s)
EOF
grep -c reset_less elab.py; grep -n 'reset_less' elab.py | head -30; cat header.py elab.py > sbcore.py && NSP=256 STEPS=40 DT=8192 C0=2048 REST=2 timeout 600 python3 tb256.py
```

<details>
<summary>Output (28 lines, click to open)</summary>

```text
21
43:        rowbuf = Signal(ROWW - W, reset_less=True)
61:        data_r = Signal(ROWW, reset_less=True)
68:            Fi = Signal(signed(FW), name=f"F{i}", reset_less=True)
115:            s0_F = Signal(signed(FW), name=f"s0_F{l}", reset_less=True)
116:            s0_F18 = Signal(signed(18), name=f"s0_F18_{l}", reset_less=True)
117:            s0_x = Signal(signed(XW), name=f"s0_x{l}", reset_less=True)
118:            s0_u = Signal(signed(UW), name=f"s0_u{l}", reset_less=True)
119:            s0_a = Signal(name=f"s0_a{l}", reset_less=True)
126:            s1_p1 = Signal(signed(MW + 18), name=f"s1_p1_{l}", reset_less=True)
127:            s1_p2 = Signal(signed(MW + 18), name=f"s1_p2_{l}", reset_less=True)
128:            s1_xu = Signal(signed(XW + 2), name=f"s1_xu{l}", reset_less=True)
129:            s1_u = Signal(signed(UW), name=f"s1_u{l}", reset_less=True)
130:            s1_xs = Signal(name=f"s1_xs{l}", reset_less=True)
131:            s1_a = Signal(name=f"s1_a{l}", reset_less=True)
132:            s1_en = Signal(signed(FW + 1), name=f"s1_en{l}", reset_less=True)
141:            s2_un = Signal(signed(40), name=f"s2_un{l}", reset_less=True)
142:            s2_xn = Signal(signed(40), name=f"s2_xn{l}", reset_less=True)
143:            s2_xs = Signal(name=f"s2_xs{l}", reset_less=True)
144:            s2_a = Signal(name=f"s2_a{l}", reset_less=True)
179:                r = Signal(v.shape(), name=f"et{stg}_{q}", reset_less=True)
182:            vr = Signal(name=f"etv{stg}", reset_less=True)
sim wall 19.58129072189331
HW   E -231256 sp 0x50f8e0218542eb917c4002d0acbb6aa084378eb6d3e6d50f08dbcd8d82232499 cycles 4580
MOD  E -231256 sp 0x50f8e0218542eb917c4002d0acbb6aa084378eb6d3e6d50f08dbcd8d82232499 flips 3282
recomputed E(hw spins) -231256
match True
[20 tool calls and 87 minutes left]
```

</details>

### Tool call 11

```bash
cd /work && python3 gen.py && (timeout 840 yosys -q -p "read_rtlil top.il; synth_ecp5 -top top; tee -o stat.txt stat" > yosys.log 2>&1; echo exit $?); grep -E "DP16KD|MULT18|LUT4|TRELLIS_FF|CCU2C|DPR16|cells" stat.txt | head; cp elab.py elab_v1.py; wc -l elab.py
```

Output:

```text
exit 0
    66787 cells
     8488   CCU2C
      114   DP16KD
    21113   LUT4
      129   MULT18X18D
      448   TRELLIS_DPR16X4
    36029   TRELLIS_FF
397 elab.py
[19 tool calls and 86 minutes left]
```

### Tool call 12

```bash
cd /work && cat elab.py
```

<details>
<summary>Output (398 lines, click to open)</summary>

```text
    def elaborate(self, platform):
        m = Module()
        from amaranth.hdl import Const, unsigned, Array

        N = N_SPINS
        P = 32 if N >= 32 else N          # update lanes
        NCH = N // P                      # chunks per sweep
        KB = max(1, (NCH - 1).bit_length())
        LB = max(1, (P - 1).bit_length())
        JB = max(1, (N - 1).bit_length())
        W = FXP_W
        ROWW = N * W
        DEPTH = 2 * N                     # rows 0..N-1 = J, row N = h, row 2N-1 = zero
        AB = (DEPTH - 1).bit_length()
        HROW = N
        ZROW = DEPTH - 1
        FW = 26                           # field accumulator, Q11.14
        XF = 24                           # x / u fractional bits
        XW = XF + 3
        UW = XF + 4
        MW = 35                           # M1/M2 Q6.29
        ONE = 1 << XF

        def sat(v, width):
            vw = len(v)
            if vw <= width:
                return v
            hi = v[width - 1:]
            ok = (hi == 0) | (hi == (1 << (vw - width + 1)) - 1)
            return Mux(ok, v[0:width],
                       Mux(v[-1], Const(1 << (width - 1), width), Const((1 << (width - 1)) - 1, width)))

        # ------------------------------------------------------------------ J / h storage
        jmem = Memory(shape=unsigned(ROWW), depth=DEPTH, init=[])
        m.submodules.jmem = jmem
        jwr = jmem.write_port()
        jrd = jmem.read_port()
        ld_en = Signal(); ld_idx = Signal(17); ld_dat = Signal(W); ld_tgt = Signal()
        m.d.sync += [ld_en.eq(self.ld_en), ld_idx.eq(self.ld_index), ld_dat.eq(self.ld_data),
                     ld_tgt.eq(self.ld_target)]
        col = ld_idx[0:JB]
        row = ld_idx[JB:2 * JB]
        rowbuf = Signal(ROWW - W, reset_less=True)
        for c in range(N - 1):
            with m.If(ld_en & (col == c)):
                m.d.sync += rowbuf[c * W:(c + 1) * W].eq(ld_dat)
        in_rng = Mux(ld_tgt, ld_idx < H_COUNT, ld_idx < J_COUNT)
        m.d.comb += [
            jwr.addr.eq(Mux(ld_tgt, HROW, row)),
            jwr.data.eq(Cat(rowbuf, ld_dat)),
            jwr.en.eq(ld_en & (col == N - 1) & in_rng),
        ]

        # ------------------------------------------------------------------ row-update pipeline
        pk_v = Signal(); pk_j = Signal(AB); pk_m = Signal(); pk_1x = Signal()
        f1_v = Signal(); f1_m = Signal(); f1_1x = Signal()
        f2_v = Signal(); f2_m = Signal(); f2_1x = Signal()
        m.d.comb += jrd.addr.eq(Mux(pk_v, pk_j, ZROW))
        m.d.sync += [f1_v.eq(pk_v), f1_m.eq(pk_m & pk_v), f1_1x.eq(pk_1x),
                     f2_v.eq(f1_v), f2_m.eq(f1_m), f2_1x.eq(f1_1x)]
        data_r = Signal(ROWW, reset_less=True)
        m.d.sync += data_r.eq(jrd.data)
        f_clear = Signal()
        f_clear_r = Signal()
        m.d.sync += f_clear_r.eq(f_clear)
        F = []
        for i in range(N):
            Fi = Signal(signed(FW), name=f"F{i}", reset_less=True)
            F.append(Fi)
            jv = data_r[i * W:(i + 1) * W].as_signed()
            op = Signal(signed(FW), name=f"op{i}")
            m.d.comb += op.eq(Mux(f2_1x, jv, jv << 1))
            opx = Signal(FW, name=f"opx{i}")
            m.d.comb += opx.eq(op.as_unsigned() ^ f2_m.replicate(FW))
            ssum = Cat(Const(1, 1), Fi.as_unsigned()) + Cat(f2_m, opx)
            with m.If(f_clear_r):
                m.d.sync += Fi.eq(0)
            with m.Else():
                m.d.sync += Fi.eq(ssum[1:FW + 1])

        # ------------------------------------------------------------------ control registers
        actv = Signal(N)
        Cn = Signal(range(NCH + 1))
        n_eff = Signal(range(N + 1))
        m.d.comb += n_eff.eq(Mux(self.n_spins > N, N, self.n_spins))

        iss_v = Signal(); iss_k = Signal(KB); iss_e = Signal()
        kreg = Signal(KB)
        m.d.comb += iss_k.eq(kreg)
        s0_v = Signal(); s0_k = Signal(KB); s0_e = Signal()
        s1_v = Signal(); s1_k = Signal(KB); s1_e = Signal()
        s2_v = Signal(); s2_k = Signal(KB); s2_e = Signal()
        m.d.sync += [s0_v.eq(iss_v), s0_k.eq(iss_k), s0_e.eq(iss_e),
                     s1_v.eq(s0_v), s1_k.eq(s0_k), s1_e.eq(s0_e),
                     s2_v.eq(s1_v), s2_k.eq(s1_k), s2_e.eq(s1_e)]
        M1 = Signal(signed(MW)); M2 = Signal(signed(MW))

        iw_v = Signal(); iw_j = Signal(JB); iw_x = Signal(signed(XW)); iw_y = Signal(signed(16))
        K1_18 = Signal(signed(18))
        iw_u = Signal(signed(UW))
        m.d.comb += iw_u.eq((K1_18 * iw_y) >> 4)

        push_mask = Signal(P); push_sgn = Signal(P)
        e_terms = []
        sp_lane = []
        for l in range(P):
            lm = Memory(shape=unsigned(XW + UW), depth=NCH, init=[])
            m.submodules[f"lm{l}"] = lm
            lr = lm.read_port(domain="comb")
            lw = lm.write_port()
            m.d.comb += lr.addr.eq(iss_k)
            Fsel = Array([F[k * P + l] for k in range(NCH)])[iss_k]
            asel = Array([actv[k * P + l] for k in range(NCH)])[iss_k]
            # S0
            s0_F = Signal(signed(FW), name=f"s0_F{l}", reset_less=True)
            s0_F18 = Signal(signed(18), name=f"s0_F18_{l}", reset_less=True)
            s0_x = Signal(signed(XW), name=f"s0_x{l}", reset_less=True)
            s0_u = Signal(signed(UW), name=f"s0_u{l}", reset_less=True)
            s0_a = Signal(name=f"s0_a{l}", reset_less=True)
            fsel_s = Signal(signed(FW), name=f"fsel{l}")
            m.d.comb += fsel_s.eq(Fsel)
            fs = fsel_s >> 3
            m.d.sync += [s0_F.eq(fsel_s), s0_F18.eq(sat(fs, 18)),
                         s0_x.eq(lr.data[0:XW]), s0_u.eq(lr.data[XW:XW + UW]), s0_a.eq(asel)]
            # S1 : multipliers
            s1_p1 = Signal(signed(MW + 18), name=f"s1_p1_{l}", reset_less=True)
            s1_p2 = Signal(signed(MW + 18), name=f"s1_p2_{l}", reset_less=True)
            s1_xu = Signal(signed(XW + 2), name=f"s1_xu{l}", reset_less=True)
            s1_u = Signal(signed(UW), name=f"s1_u{l}", reset_less=True)
            s1_xs = Signal(name=f"s1_xs{l}", reset_less=True)
            s1_a = Signal(name=f"s1_a{l}", reset_less=True)
            s1_en = Signal(signed(FW + 1), name=f"s1_en{l}", reset_less=True)
            xq = s0_x[XF - 16:XF + 2].as_signed()
            m.d.sync += [s1_p1.eq(M1 * xq), s1_p2.eq(M2 * s0_F18),
                         s1_xu.eq(s0_x + s0_u), s1_u.eq(s0_u), s1_xs.eq(s0_x[-1]), s1_a.eq(s0_a),
                         s1_en.eq(Mux(s0_a, Mux(s0_x[-1], -s0_F, s0_F), 0))]
            e_terms.append(s1_en)
            sp_lane.append(~s1_xs & s1_a)
            # S2 : momentum / position
            d = (s1_p2 >> 16) - (s1_p1 >> 21)
            s2_un = Signal(signed(40), name=f"s2_un{l}", reset_less=True)
            s2_xn = Signal(signed(40), name=f"s2_xn{l}", reset_less=True)
            s2_xs = Signal(name=f"s2_xs{l}", reset_less=True)
            s2_a = Signal(name=f"s2_a{l}", reset_less=True)
            m.d.sync += [s2_un.eq(s1_u + d), s2_xn.eq(s1_xu + d), s2_xs.eq(s1_xs), s2_a.eq(s1_a)]
            # S3 : wall, write-back, flip detect
            hi = s2_xn > ONE
            lo = s2_xn < -ONE
            x_out = Signal(signed(XW), name=f"x_out{l}")
            u_out = Signal(signed(UW), name=f"u_out{l}")
            m.d.comb += [x_out.eq(Mux(hi, ONE, Mux(lo, -ONE, s2_xn))),
                         u_out.eq(Mux(hi | lo, 0, s2_un))]
            newneg = s2_xn[-1]
            m.d.comb += [push_mask[l].eq(s2_a & (newneg != s2_xs)), push_sgn[l].eq(newneg)]
            with m.If(iw_v & (iw_j[0:LB] == l)):
                m.d.comb += [lw.addr.eq(iw_j[LB:]), lw.data.eq(Cat(iw_x, iw_u)), lw.en.eq(1)]
            with m.Else():
                m.d.comb += [lw.addr.eq(s2_k), lw.data.eq(Cat(x_out, u_out)),
                             lw.en.eq(s2_v & ~s2_e & s2_a)]

        sp_cur = Signal(N)
        for k in range(NCH):
            with m.If(s1_v & s1_e & (s1_k == k)):
                m.d.sync += sp_cur[k * P:(k + 1) * P].eq(Cat(*sp_lane))

        # ------------------------------------------------------------------ energy reduction tree
        level = e_terms
        lvalid = s1_v & s1_e
        stg = 0
        while len(level) > 1:
            for _ in range(2):
                if len(level) > 1:
                    nl = [level[a] + level[a + 1] for a in range(0, len(level) - 1, 2)]
                    if len(level) % 2:
                        nl.append(level[-1])
                    level = nl
            regs = []
            for q, v in enumerate(level):
                r = Signal(v.shape(), name=f"et{stg}_{q}", reset_less=True)
                m.d.sync += r.eq(v)
                regs.append(r)
            vr = Signal(name=f"etv{stg}", reset_less=True)
            m.d.sync += vr.eq(lvalid)
            level, lvalid = regs, vr
            stg += 1
        E2 = Signal(signed(36))
        E2_clr = Signal()
        with m.If(E2_clr):
            m.d.sync += E2.eq(0)
        with m.Elif(lvalid):
            m.d.sync += E2.eq(E2 + level[0])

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

        fsm_pk_v = Signal(); fsm_pk_j = Signal(AB); fsm_pk_m = Signal()
        m.d.comb += [
            pk_v.eq(fsm_pk_v | do_pick),
            pk_j.eq(Mux(do_pick, Cat(bidx, cur_k), fsm_pk_j)),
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
        S_IDLE, S_SETUP, S_MUL, S_MULST, S_ICLR, S_ISP, S_IWAIT, S_STEP, S_FH, S_FHW, S_FE, S_FEW, S_FCMP = range(13)
        state = Signal(4)
        cnt = Signal(4)
        jcnt = Signal(range(N + 1))
        iss_cnt = Signal(range(NCH + 1))
        sc = Signal(16)
        rs = Signal(8)
        first = Signal()
        bestE = Signal(signed(36))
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
            step_done.eq((iss_cnt == Cn) & ~s0_v & ~s1_v & ~s2_v & q_empty & ~cur_v & ~f1_v & ~f2_v),
            last.eq((sc + 1) >= self.n_steps),
        ]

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
                        m.d.sync += M2.eq(sat(mul_acc >> 25, MW))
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
                m.d.comb += [f_clear.eq(1), fsm_pk_v.eq(1), fsm_pk_j.eq(HROW), fsm_pk_m.eq(0)]
                m.d.sync += [m1acc.eq(m10 << 16), jcnt.eq(0), cnt.eq(0)]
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
                m.d.sync += cnt.eq(cnt + 1)
                with m.If(cnt == 2):
                    m.d.sync += [iss_cnt.eq(0), sc.eq(0), M1.eq(M1_0)]
                    with m.If(self.n_steps == 0):
                        m.d.sync += state.eq(S_FH)
                    with m.Else():
                        m.d.sync += state.eq(S_STEP)
            with m.Case(S_STEP):
                m.d.comb += [
                    pick_en.eq((iss_cnt + 3) >= Cn),
                    iss_v.eq((iss_cnt < Cn) | (step_done & ~last & (Cn != 0))),
                ]
                with m.If(step_done):
                    m.d.sync += [iss_cnt.eq(1), sc.eq(sc + 1), m1acc.eq(m1acc - dm), M1.eq(M1_next)]
                    with m.If(last):
                        m.d.sync += [state.eq(S_FH), iss_cnt.eq(0)]
                with m.Elif(iss_cnt < Cn):
                    m.d.sync += iss_cnt.eq(iss_cnt + 1)
            with m.Case(S_FH):
                m.d.comb += [fsm_pk_v.eq(1), fsm_pk_j.eq(HROW), fsm_pk_m.eq(0)]
                m.d.sync += [cnt.eq(0), state.eq(S_FHW)]
            with m.Case(S_FHW):
                m.d.sync += cnt.eq(cnt + 1)
                with m.If(cnt == 1):
                    m.d.sync += [iss_cnt.eq(0), state.eq(Mux(Cn == 0, S_FEW, S_FE)), cnt.eq(0)]
                m.d.comb += E2_clr.eq(1)
            with m.Case(S_FE):
                m.d.comb += [iss_v.eq(1), iss_e.eq(1)]
                m.d.sync += iss_cnt.eq(iss_cnt + 1)
                with m.If(iss_cnt == Cn - 1):
                    m.d.sync += [state.eq(S_FEW), cnt.eq(0)]
            with m.Case(S_FEW):
                m.d.sync += cnt.eq(cnt + 1)
                with m.If(cnt == 9):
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
                kreg.eq(0),
                state.eq(S_SETUP), mul_idx.eq(0), busy.eq(1), done.eq(0), cyc.eq(0),
                prng.eq(Mux(self.seed == 0, 0x2545F491, self.seed)),
                actv.eq(Cat(*[n_eff > i for i in range(N)])),
                Cn.eq((n_eff + (P - 1)) >> LB),
                rs.eq(0), first.eq(1), bestE.eq(0), best_sp.eq(0),
                q_wp.eq(0), q_rp.eq(0), q_cnt.eq(0), cur_v.eq(0),
            ]
        return m
[18 tool calls and 86 minutes left]
```

</details>

## Final answer

```python
    def elaborate(self, platform):
        m = Module()
        from amaranth.hdl import Const, unsigned, Array

        N = N_SPINS
        P = 32 if N >= 32 else N          # update lanes
        NCH = N // P                      # chunks per sweep
        KB = max(1, (NCH - 1).bit_length())
        LB = max(1, (P - 1).bit_length())
        JB = max(1, (N - 1).bit_length())
        W = FXP_W
        ROWW = N * W
        DEPTH = 2 * N                     # rows 0..N-1 = J, row N = h, row 2N-1 = zero
        AB = (DEPTH - 1).bit_length()
        HROW = N
        ZROW = DEPTH - 1
        FW = 26                           # field accumulator, Q11.14
        XF = 24                           # x / u fractional bits
        XW = XF + 3
        UW = XF + 4
        MW = 35                           # M1/M2 Q6.29
        ONE = 1 << XF

        def sat(v, width):
            vw = len(v)
            if vw <= width:
                return v
            hi = v[width - 1:]
            ok = (hi == 0) | (hi == (1 << (vw - width + 1)) - 1)
            return Mux(ok, v[0:width],
                       Mux(v[-1], Const(1 << (width - 1), width), Const((1 << (width - 1)) - 1, width)))

        # ------------------------------------------------------------------ J / h storage
        jmem = Memory(shape=unsigned(ROWW), depth=DEPTH, init=[])
        m.submodules.jmem = jmem
        jwr = jmem.write_port()
        jrd = jmem.read_port()
        ld_en = Signal(); ld_idx = Signal(17); ld_dat = Signal(W); ld_tgt = Signal()
        m.d.sync += [ld_en.eq(self.ld_en), ld_idx.eq(self.ld_index), ld_dat.eq(self.ld_data),
                     ld_tgt.eq(self.ld_target)]
        col = ld_idx[0:JB]
        row = ld_idx[JB:2 * JB]
        rowbuf = Signal(ROWW - W, reset_less=True)
        for c in range(N - 1):
            with m.If(ld_en & (col == c)):
                m.d.sync += rowbuf[c * W:(c + 1) * W].eq(ld_dat)
        in_rng = Mux(ld_tgt, ld_idx < H_COUNT, ld_idx < J_COUNT)
        m.d.comb += [
            jwr.addr.eq(Mux(ld_tgt, HROW, row)),
            jwr.data.eq(Cat(rowbuf, ld_dat)),
            jwr.en.eq(ld_en & (col == N - 1) & in_rng),
        ]

        # ------------------------------------------------------------------ row-update pipeline
        pk_v = Signal(); pk_j = Signal(AB); pk_m = Signal(); pk_1x = Signal()
        f1_v = Signal(); f1_m = Signal(); f1_1x = Signal()
        f2_v = Signal(); f2_m = Signal(); f2_1x = Signal()
        m.d.comb += jrd.addr.eq(Mux(pk_v, pk_j, ZROW))
        m.d.sync += [f1_v.eq(pk_v), f1_m.eq(pk_m & pk_v), f1_1x.eq(pk_1x),
                     f2_v.eq(f1_v), f2_m.eq(f1_m), f2_1x.eq(f1_1x)]
        data_r = Signal(ROWW, reset_less=True)
        m.d.sync += data_r.eq(jrd.data)
        f_clear = Signal()
        f_clear_r = Signal()
        m.d.sync += f_clear_r.eq(f_clear)
        F = []
        for i in range(N):
            Fi = Signal(signed(FW), name=f"F{i}", reset_less=True)
            F.append(Fi)
            jv = data_r[i * W:(i + 1) * W].as_signed()
            op = Signal(signed(FW), name=f"op{i}")
            m.d.comb += op.eq(Mux(f2_1x, jv, jv << 1))
            opx = Signal(FW, name=f"opx{i}")
            m.d.comb += opx.eq(op.as_unsigned() ^ f2_m.replicate(FW))
            ssum = Cat(Const(1, 1), Fi.as_unsigned()) + Cat(f2_m, opx)
            with m.If(f_clear_r):
                m.d.sync += Fi.eq(0)
            with m.Else():
                m.d.sync += Fi.eq(ssum[1:FW + 1])

        # ------------------------------------------------------------------ control registers
        actv = Signal(N)
        Cn = Signal(range(NCH + 1))
        n_eff = Signal(range(N + 1))
        m.d.comb += n_eff.eq(Mux(self.n_spins > N, N, self.n_spins))

        iss_v = Signal(); iss_k = Signal(KB); iss_e = Signal()
        kreg = Signal(KB)
        m.d.comb += iss_k.eq(kreg)
        s0_v = Signal(); s0_k = Signal(KB); s0_e = Signal()
        s1_v = Signal(); s1_k = Signal(KB); s1_e = Signal()
        s2_v = Signal(); s2_k = Signal(KB); s2_e = Signal()
        m.d.sync += [s0_v.eq(iss_v), s0_k.eq(iss_k), s0_e.eq(iss_e),
                     s1_v.eq(s0_v), s1_k.eq(s0_k), s1_e.eq(s0_e),
                     s2_v.eq(s1_v), s2_k.eq(s1_k), s2_e.eq(s1_e)]
        M1 = Signal(signed(MW)); M2 = Signal(signed(MW))

        iw_v = Signal(); iw_j = Signal(JB); iw_x = Signal(signed(XW)); iw_y = Signal(signed(16))
        K1_18 = Signal(signed(18))
        iw_u = Signal(signed(UW))
        m.d.comb += iw_u.eq((K1_18 * iw_y) >> 4)

        push_mask = Signal(P); push_sgn = Signal(P)
        e_terms = []
        sp_lane = []
        for l in range(P):
            lm = Memory(shape=unsigned(XW + UW), depth=NCH, init=[])
            m.submodules[f"lm{l}"] = lm
            lr = lm.read_port(domain="comb")
            lw = lm.write_port()
            m.d.comb += lr.addr.eq(iss_k)
            Fsel = Array([F[k * P + l] for k in range(NCH)])[iss_k]
            asel = Array([actv[k * P + l] for k in range(NCH)])[iss_k]
            # S0
            s0_F = Signal(signed(FW), name=f"s0_F{l}", reset_less=True)
            s0_F18 = Signal(signed(18), name=f"s0_F18_{l}", reset_less=True)
            s0_x = Signal(signed(XW), name=f"s0_x{l}", reset_less=True)
            s0_u = Signal(signed(UW), name=f"s0_u{l}", reset_less=True)
            s0_a = Signal(name=f"s0_a{l}", reset_less=True)
            fsel_s = Signal(signed(FW), name=f"fsel{l}")
            m.d.comb += fsel_s.eq(Fsel)
            fs = fsel_s >> 3
            m.d.sync += [s0_F.eq(fsel_s), s0_F18.eq(sat(fs, 18)),
                         s0_x.eq(lr.data[0:XW]), s0_u.eq(lr.data[XW:XW + UW]), s0_a.eq(asel)]
            # S1 : multipliers
            s1_p1 = Signal(signed(MW + 18), name=f"s1_p1_{l}", reset_less=True)
            s1_p2 = Signal(signed(MW + 18), name=f"s1_p2_{l}", reset_less=True)
            s1_xu = Signal(signed(XW + 2), name=f"s1_xu{l}", reset_less=True)
            s1_u = Signal(signed(UW), name=f"s1_u{l}", reset_less=True)
            s1_xs = Signal(name=f"s1_xs{l}", reset_less=True)
            s1_a = Signal(name=f"s1_a{l}", reset_less=True)
            s1_en = Signal(signed(FW + 1), name=f"s1_en{l}", reset_less=True)
            xq = s0_x[XF - 16:XF + 2].as_signed()
            m.d.sync += [s1_p1.eq(M1 * xq), s1_p2.eq(M2 * s0_F18),
                         s1_xu.eq(s0_x + s0_u), s1_u.eq(s0_u), s1_xs.eq(s0_x[-1]), s1_a.eq(s0_a),
                         s1_en.eq(Mux(s0_a, Mux(s0_x[-1], -s0_F, s0_F), 0))]
            e_terms.append(s1_en)
            sp_lane.append(~s1_xs & s1_a)
            # S2 : momentum / position
            d = (s1_p2 >> 16) - (s1_p1 >> 21)
            s2_un = Signal(signed(40), name=f"s2_un{l}", reset_less=True)
            s2_xn = Signal(signed(40), name=f"s2_xn{l}", reset_less=True)
            s2_xs = Signal(name=f"s2_xs{l}", reset_less=True)
            s2_a = Signal(name=f"s2_a{l}", reset_less=True)
            m.d.sync += [s2_un.eq(s1_u + d), s2_xn.eq(s1_xu + d), s2_xs.eq(s1_xs), s2_a.eq(s1_a)]
            # S3 : wall, write-back, flip detect
            hi = s2_xn > ONE
            lo = s2_xn < -ONE
            x_out = Signal(signed(XW), name=f"x_out{l}")
            u_out = Signal(signed(UW), name=f"u_out{l}")
            m.d.comb += [x_out.eq(Mux(hi, ONE, Mux(lo, -ONE, s2_xn))),
                         u_out.eq(Mux(hi | lo, 0, s2_un))]
            newneg = s2_xn[-1]
            m.d.comb += [push_mask[l].eq(s2_a & (newneg != s2_xs)), push_sgn[l].eq(newneg)]
            with m.If(iw_v & (iw_j[0:LB] == l)):
                m.d.comb += [lw.addr.eq(iw_j[LB:]), lw.data.eq(Cat(iw_x, iw_u)), lw.en.eq(1)]
            with m.Else():
                m.d.comb += [lw.addr.eq(s2_k), lw.data.eq(Cat(x_out, u_out)),
                             lw.en.eq(s2_v & ~s2_e & s2_a)]

        sp_cur = Signal(N)
        for k in range(NCH):
            with m.If(s1_v & s1_e & (s1_k == k)):
                m.d.sync += sp_cur[k * P:(k + 1) * P].eq(Cat(*sp_lane))

        # ------------------------------------------------------------------ energy reduction tree
        level = e_terms
        lvalid = s1_v & s1_e
        stg = 0
        while len(level) > 1:
            for _ in range(2):
                if len(level) > 1:
                    nl = [level[a] + level[a + 1] for a in range(0, len(level) - 1, 2)]
                    if len(level) % 2:
                        nl.append(level[-1])
                    level = nl
            regs = []
            for q, v in enumerate(level):
                r = Signal(v.shape(), name=f"et{stg}_{q}", reset_less=True)
                m.d.sync += r.eq(v)
                regs.append(r)
            vr = Signal(name=f"etv{stg}", reset_less=True)
            m.d.sync += vr.eq(lvalid)
            level, lvalid = regs, vr
            stg += 1
        E2 = Signal(signed(36))
        E2_clr = Signal()
        with m.If(E2_clr):
            m.d.sync += E2.eq(0)
        with m.Elif(lvalid):
            m.d.sync += E2.eq(E2 + level[0])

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

        fsm_pk_v = Signal(); fsm_pk_j = Signal(AB); fsm_pk_m = Signal()
        m.d.comb += [
            pk_v.eq(fsm_pk_v | do_pick),
            pk_j.eq(Mux(do_pick, Cat(bidx, cur_k), fsm_pk_j)),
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
        S_IDLE, S_SETUP, S_MUL, S_MULST, S_ICLR, S_ISP, S_IWAIT, S_STEP, S_FH, S_FHW, S_FE, S_FEW, S_FCMP = range(13)
        state = Signal(4)
        cnt = Signal(4)
        jcnt = Signal(range(N + 1))
        iss_cnt = Signal(range(NCH + 1))
        sc = Signal(16)
        rs = Signal(8)
        first = Signal()
        bestE = Signal(signed(36))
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
            step_done.eq((iss_cnt == Cn) & ~s0_v & ~s1_v & ~s2_v & q_empty & ~cur_v & ~f1_v & ~f2_v),
            last.eq((sc + 1) >= self.n_steps),
        ]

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
                        m.d.sync += M2.eq(sat(mul_acc >> 25, MW))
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
                m.d.comb += [f_clear.eq(1), fsm_pk_v.eq(1), fsm_pk_j.eq(HROW), fsm_pk_m.eq(0)]
                m.d.sync += [m1acc.eq(m10 << 16), jcnt.eq(0), cnt.eq(0)]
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
                m.d.sync += cnt.eq(cnt + 1)
                with m.If(cnt == 2):
                    m.d.sync += [iss_cnt.eq(0), sc.eq(0), M1.eq(M1_0)]
                    with m.If(self.n_steps == 0):
                        m.d.sync += state.eq(S_FH)
                    with m.Else():
                        m.d.sync += state.eq(S_STEP)
            with m.Case(S_STEP):
                m.d.comb += [
                    pick_en.eq((iss_cnt + 3) >= Cn),
                    iss_v.eq((iss_cnt < Cn) | (step_done & ~last & (Cn != 0))),
                ]
                with m.If(step_done):
                    m.d.sync += [iss_cnt.eq(1), sc.eq(sc + 1), m1acc.eq(m1acc - dm), M1.eq(M1_next)]
                    with m.If(last):
                        m.d.sync += [state.eq(S_FH), iss_cnt.eq(0)]
                with m.Elif(iss_cnt < Cn):
                    m.d.sync += iss_cnt.eq(iss_cnt + 1)
            with m.Case(S_FH):
                m.d.comb += [fsm_pk_v.eq(1), fsm_pk_j.eq(HROW), fsm_pk_m.eq(0)]
                m.d.sync += [cnt.eq(0), state.eq(S_FHW)]
            with m.Case(S_FHW):
                m.d.sync += cnt.eq(cnt + 1)
                with m.If(cnt == 1):
                    m.d.sync += [iss_cnt.eq(0), state.eq(Mux(Cn == 0, S_FEW, S_FE)), cnt.eq(0)]
                m.d.comb += E2_clr.eq(1)
            with m.Case(S_FE):
                m.d.comb += [iss_v.eq(1), iss_e.eq(1)]
                m.d.sync += iss_cnt.eq(iss_cnt + 1)
                with m.If(iss_cnt == Cn - 1):
                    m.d.sync += [state.eq(S_FEW), cnt.eq(0)]
            with m.Case(S_FEW):
                m.d.sync += cnt.eq(cnt + 1)
                with m.If(cnt == 9):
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
                kreg.eq(0),
                state.eq(S_SETUP), mul_idx.eq(0), busy.eq(1), done.eq(0), cyc.eq(0),
                prng.eq(Mux(self.seed == 0, 0x2545F491, self.seed)),
                actv.eq(Cat(*[n_eff > i for i in range(N)])),
                Cn.eq((n_eff + (P - 1)) >> LB),
                rs.eq(0), first.eq(1), bestE.eq(0), best_sp.eq(0),
                q_wp.eq(0), q_rp.eq(0), q_cnt.eq(0), cur_v.eq(0),
            ]
        return m
```
