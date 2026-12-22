# GPT-6-ASTRA, seed 28, iteration 1

**Status:** answered · **Tool calls:** 9 of 30 · **Tool time:** 3 of 90 min · **Output tokens:** 26,739 · [Jump to the final answer](#final-answer)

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
pwd; python3 - <<'PY'
import amaranth
print(amaranth.__version__)
PY
yosys -V
ls /usr/share/yosys/ecp5; cat /usr/share/yosys/ecp5/brams.txt
```

Output:

```text
[exit code 1]
/work
0.5.9
Yosys 0.72+34 (git sha1 f91aacab1, Release, Clang /usr/bin/clang++ 21.1.8)
stderr:
ls: cannot access '/usr/share/yosys/ecp5': No such file or directory
cat: /usr/share/yosys/ecp5/brams.txt: No such file or directory
[29 tool calls and 89 minutes left]
```

### Tool call 2

```bash
which yosys; find / -path '*/ecp5/brams.txt' -o -path '*/ecp5/brams_map.v' 2>/dev/null | head -10; yosys -Q -T -p 'help synth_ecp5'
```

Output:

```text
[exit code 0]
/usr/local/bin/yosys

-- Running command `help synth_ecp5' --

    synth_ecp5 [options]

This command runs synthesis for ECP5 FPGAs.

This is a wrapper pass, for details take a look at help message for synth_lattice.
stderr:
[28 tool calls and 89 minutes left]
```

### Tool call 3

```bash
yosys-config --datdir 2>/dev/null || true; find /usr/local -iname '*bram*' -o -iname '*lattice*' 2>/dev/null | head -25; yosys -Q -T -p 'help synth_lattice'
```

<details>
<summary>Output (183 lines, click to open)</summary>

```text
[exit code 0]
/usr/local/lib/python3.12/site-packages/amaranth/vendor/__pycache__/_lattice.cpython-312.pyc
/usr/local/lib/python3.12/site-packages/amaranth/vendor/_lattice.py

-- Running command `help synth_lattice' --

    synth_lattice [options]

This command runs synthesis for Lattice FPGAs (excluding iCE40).

    -top <module>
        use the specified module as top module

    -family <family>
        run synthesis for the specified Lattice architecture
        generate the synthesis netlist for the specified family.
        supported values:
        - ecp5: ECP5
        - xo2: MachXO2
        - xo3: MachXO3L/LF
        - xo3d: MachXO3D
        - lifcl: CrossLink-NX
        - lfd2nx: Certus-NX

    -edif <file>
        write the design to the specified EDIF file. writing of an output file
        is omitted if this parameter is not specified.

    -json <file>
        write the design to the specified JSON file. writing of an output file
        is omitted if this parameter is not specified.

    -run <from_label>:<to_label>
        only run the commands between the labels (see below). an empty
        from label is synonymous to 'begin', and empty to label is
        synonymous to the end of the command list.

    -noflatten
        do not flatten design before synthesis

    -dff
        run 'abc9' with -dff option

    -noccu2
        do not use CCU2 cells in output netlist

    -nodffe
        do not use flipflops with CE in output netlist

    -nobram
        do not use block RAM cells in output netlist

    -nolutram
        do not use LUT RAM cells in output netlist

    -nowidelut
        do not use PFU muxes to implement LUTs larger than LUT4s
        (by default enabled on MachXO2/XO3/XO3D)

    -widelut
        force use of PFU muxes to implement LUTs larger than LUT4s

    -asyncprld
        use async PRLD mode to implement ALDFF (EXPERIMENTAL)

    -iopad
        insert IO buffers
        (by default enabled on Nexus FPGAs)

    -noiopad
        do not insert IO buffers

    -nodsp
        do not infer DSP multipliers

    -no-rw-check
        marks all recognized read ports as "return don't-care value on
        read/write collision" (same result as setting the no_rw_check
        attribute on all memories).

    -cmp2softlogic
        implement constant comparisons in soft logic, do not involve
        hard carry chains

    -latches <info|warn|error>
        select the behaviour for latches that cannot be mapped to a
        dedicated hardware primitive and are implemented using LUTs
        instead. 'error' (the default) aborts synthesis, 'warn' only
        prints a warning, and 'info' permits them with an info-level message.
        Latches explicitly requested with 'always_latch' are always permitted.
        (ignored with -asyncprld, which has a latch primitive)


The following commands are executed by this synthesis command:

    begin:
        read_verilog -lib -specify -DTIMING=1 +/lattice/cells_sim.v +/lattice/cells_bb.v
        hierarchy -check -top <top>

    coarse:
        proc -latches error
        check
        flatten
        tribuf -logic
        deminout
        opt_expr
        check
        opt_clean
        opt -nodffe -nosdff
        fsm
        opt
        wreduce
        peepopt
        opt_clean
        share
        techmap -map +/cmp2lut.v -D LUT_WIDTH=4
        opt_expr
        opt_clean
        alumacc -macc-only    (only if -family lifcl/lfd2nx and unless -nodsp)
        maccmap -unmap    (only if -family lifcl/lfd2nx and unless -nodsp)
        opt_clean    (only if -family lifcl/lfd2nx and unless -nodsp)
        lattice_dsp_nexus    (only if -family lifcl/lfd2nx and unless -nodsp)
        techmap -map +/mul2dsp.v [...]    (unless -nodsp)
        techmap -map +/lattice/dsp_map.v    (unless -nodsp)
        booth    (only if '-family xo3')
        alumacc
        opt
        memory -nomap [-no-rw-check]
        opt_clean

    map_ram:
        memory_libmap -lib +/lattice/lutrams.txt -lib +/lattice/brams.txt [-no-auto-block] [-no-auto-distributed]    (-no-auto-block if -nobram, -no-auto-distributed if -nolutram)
        techmap -map +/lattice/lutrams_map.v -map +/lattice/brams_map.v

    map_ffram:
        opt -fast -mux_undef -undriven -fine
        memory_map
        opt -undriven -fine -mux_undef

    map_gates:
        techmap -map +/techmap.v -map +/lattice/arith_map.v
        iopadmap -bits -outpad OB I:O -inpad IB O:I -toutpad OBZ ~T:I:O -tinoutpad BB ~T:O:I:B A:top    (only if '-iopad')
        attrmvcp -attr src -attr LOC t:OB %x:+[O] t:OBZ %x:+[O] t:BB %x:+[B]
        attrmvcp -attr src -attr LOC -driven t:IB %x:+[I]
        opt -fast

    map_ffs:
        opt_clean
        dfflegalize -cell $_DFF_?_ 01 -cell $_DFF_?P?_ r -cell $_SDFF_?P?_ r [-cell $_DFFE_??_ 01 -cell $_DFFE_?P??_ r -cell $_SDFFE_?P??_ r] [-cell $_ALDFF_?P_ x -cell $_ALDFFE_?P?_ x] [-cell $_DLATCH_?_ x]    ($_ALDFF_*_ only if -asyncprld, $_DLATCH_* only if not -asyncprld, $_*DFFE_* only if not -nodffe)
        opt_merge
        zinit -all w:* t:$_DFF_?_ t:$_DFFE_??_ t:$_SDFF*    (only if -dff)
        techmap -D NO_LUT -map +/lattice/cells_map.v
        opt_expr -undriven -mux_undef
        simplemap
        lattice_gsr
        attrmvcp -copy -attr syn_useioff
        opt_clean

    map_luts:
        check -latchonly -assert    (skip if -asyncprld; only if -latches error, the default)
        techmap -map +/lattice/latches_map.v    (skip if -asyncprld)
        abc9 -W 300
        clean

    map_cells:
        techmap -map +/lattice/cells_map.v
        opt_lut_ins -tech lattice
        clean

    check:
        autoname
        hierarchy -check
        stat
        check -noinit
        blackbox =A:whitebox

    edif:
        write_edif <file-name>

    json:
        write_json <file-name>
stderr:
[27 tool calls and 89 minutes left]
```

</details>

### Tool call 4

```bash
cat > memtest.py <<'PY'
from amaranth import *
from amaranth.lib.memory import Memory
from amaranth.back import rtlil
class T(Elaboratable):
 def elaborate(self, p):
  m=Module(); m.submodules.mem=mem=Memory(shape=32,depth=256,init=[])
  self.w=mem.write_port(granularity=16); self.r=mem.read_port()
  return m
t=T(); from amaranth.hdl import Fragment
f=Fragment.get(t,None)
open('memtest.il','w').write(rtlil.convert(f,ports=[t.w.en,t.w.addr,t.w.data,t.r.en,t.r.addr,t.r.data]))
PY
python3 memtest.py
yosys -Q -T -p 'read_rtlil memtest.il; synth_ecp5 -top top; stat' > memtest.log 2>&1
tail -45 memtest.log
```

<details>
<summary>Output (47 lines, click to open)</summary>

```text
[exit code 0]

        +----------Count including submodules.
        | 
        1 top

        +----------Count including submodules.
        | 
       88 wires
      249 wire bits
       88 public wires
      249 public wire bits
        8 ports
       85 port bits
        - memories
        - memory bits
        - processes
        1 cells
        1   DP16KD
      118 submodules
       40   LUT4
        2   PFUMX
       76   TRELLIS_FF

2.52. Executing CHECK pass (checking for obvious problems).
Checking module top...
Found and reported 0 problems.

3. Printing statistics.

=== top ===

        +----------Local Count, excluding submodules.
        | 
       88 wires
      249 wire bits
       88 public wires
      249 public wire bits
        8 ports
       85 port bits
      119 cells
        1   DP16KD
       40   LUT4
        2   PFUMX
       76   TRELLIS_FF
stderr:
[26 tool calls and 89 minutes left]
```

</details>

### Tool call 5

```bash
grep -A12 -B10 -E 'DP16KD|emulat|transpar|Mapping memory|mapping memory|byte|read port' memtest.log | head -160; yosys -Q -T -p 'read_rtlil memtest.il; synth_ecp5 -top top; write_verilog memtest.v' >/dev/null 2>&1; head -110 memtest.v
```

<details>
<summary>Output (103 lines, click to open)</summary>

```text
[exit code 0]
Generating RTLIL representation for module `\OBZ'.
Generating RTLIL representation for module `\OBZPU'.
Generating RTLIL representation for module `\OBZPD'.
Generating RTLIL representation for module `\OBCO'.
Generating RTLIL representation for module `\BB'.
Generating RTLIL representation for module `\BBPU'.
Generating RTLIL representation for module `\BBPD'.
Generating RTLIL representation for module `\ILVDS'.
Generating RTLIL representation for module `\OLVDS'.
Generating RTLIL representation for module `\CCU2C'.
Generating RTLIL representation for module `\DP16KD'.
Successfully finished Verilog frontend.

2.2. Executing Verilog-2005 frontend: /opt/oss-cad-suite/lib/../share/yosys/lattice/cells_bb_ecp5.v
Parsing Verilog input from `/opt/oss-cad-suite/lib/../share/yosys/lattice/cells_bb_ecp5.v' to AST representation.
Generating RTLIL representation for module `\GSR'.
Generating RTLIL representation for module `\PUR'.
Generating RTLIL representation for module `\SGSR'.
Generating RTLIL representation for module `\PDPW16KD'.
Generating RTLIL representation for module `\MULT18X18D'.
Generating RTLIL representation for module `\ALU54B'.
Generating RTLIL representation for module `\CLKDIVF'.
Generating RTLIL representation for module `\PCSCLKDIV'.
--

2.26.9. Executing OPT_CLEAN pass (remove unused cells and wires).
Finding unused cells or wires in module \top..

2.26.10. Executing MEMORY_COLLECT pass (generating $mem cells).

2.27. Executing OPT_CLEAN pass (remove unused cells and wires).
Finding unused cells or wires in module \top..

2.28. Executing MEMORY_LIBMAP pass (mapping memories to cells).
mapping memory top.mem via $__PDPW16KD_
<suppressed ~479 debug messages>

2.29. Executing TECHMAP pass (map to technology primitives).

2.29.1. Executing Verilog-2005 frontend: /opt/oss-cad-suite/lib/../share/yosys/lattice/lutrams_map_trellis.v
Parsing Verilog input from `/opt/oss-cad-suite/lib/../share/yosys/lattice/lutrams_map_trellis.v' to AST representation.
Generating RTLIL representation for module `$__TRELLIS_DPR16X4_'.
Successfully finished Verilog frontend.

2.29.2. Executing Verilog-2005 frontend: /opt/oss-cad-suite/lib/../share/yosys/lattice/brams_map_16kd.v
Parsing Verilog input from `/opt/oss-cad-suite/lib
... [5,789 characters cut] ...
m.0.0_DIA9 ;
  wire \mem.0.0_DIB0 ;
  wire \mem.0.0_DIB1 ;
  wire \mem.0.0_DIB10 ;
  wire \mem.0.0_DIB11 ;
  wire \mem.0.0_DIB12 ;
  wire \mem.0.0_DIB13 ;
  wire \mem.0.0_DIB14 ;
  wire \mem.0.0_DIB15 ;
  wire \mem.0.0_DIB2 ;
  wire \mem.0.0_DIB3 ;
  wire \mem.0.0_DIB4 ;
  wire \mem.0.0_DIB5 ;
  wire \mem.0.0_DIB6 ;
  wire \mem.0.0_DIB7 ;
  wire \mem.0.0_DIB8 ;
  wire \mem.0.0_DIB9 ;
  (* force_downto = 1 *)
  (* src = "/opt/oss-cad-suite/lib/../share/yosys/lattice/cells_map_trellis.v:108.23-108.24" *)
  wire [2:0] \mem.0.0_DOA0 ;
  (* force_downto = 1 *)
  (* src = "/opt/oss-cad-suite/lib/../share/yosys/lattice/cells_map_trellis.v:108.23-108.24" *)
  wire [2:0] \mem.0.0_DOA1 ;
  (* force_downto = 1 *)
  (* src = "/opt/oss-cad-suite/lib/../share/yosys/lattice/cells_map_trellis.v:108.23-108.24" *)
  wire [2:0] \mem.0.0_DOA10 ;
  (* force_downto = 1 *)
  (* src = "/opt/oss-cad-suite/lib/../share/yosys/lattice/cells_map_trellis.v:108.23-108.24" *)
  wire [2:0] \mem.0.0_DOA11 ;
  (* force_downto = 1 *)
  (* src = "/opt/oss-cad-suite/lib/../share/yosys/lattice/cells_map_trellis.v:108.23-108.24" *)
  wire [2:0] \mem.0.0_DOA12 ;
  (* force_downto = 1 *)
  (* src = "/opt/oss-cad-suite/lib/../share/yosys/lattice/cells_map_trellis.v:108.23-108.24" *)
  wire [2:0] \mem.0.0_DOA13 ;
  (* force_downto = 1 *)
  (* src = "/opt/oss-cad-suite/lib/../share/yosys/lattice/cells_map_trellis.v:108.23-108.24" *)
  wire [2:0] \mem.0.0_DOA14 ;
  (* force_downto = 1 *)
  (* src = "/opt/oss-cad-suite/lib/../share/yosys/lattice/cells_map_trellis.v:108.23-108.24" *)
  wire [2:0] \mem.0.0_DOA15 ;
  wire \mem.0.0_DOA15_TRELLIS_FF_Q_DI ;
  (* src = "/opt/oss-cad-suite/lib/../share/yosys/lattice/cells_map_trellis.v:133.22-133.24" *)
  wire \mem.0.0_DOA15_TRELLIS_FF_Q_DI_PFUMX_Z_ALUT ;
  (* src = "/opt/oss-cad-suite/lib/../share/yosys/lattice/cells_map_trellis.v:133.18-133.20" *)
  wire \mem.0.0_DOA15_TRELLIS_FF_Q_DI_PFUMX_Z_BLUT ;
  wire \mem.0.0_DOA16 ;
  wire \mem.0.0_DOA17 ;
  (* force_downto = 1 *)
  (* src = "/opt/oss-cad-suite/lib/../share/yosys/lattice/cells_map_trellis.v:108.23-108.24" *)
  wire [2:0] \mem.0.0_DOA2 ;
  (* force_downto = 1 *)
  (* src = "/opt/oss-cad-suite/lib/../share/yosys/lattice/cells_map_trellis.v:108.23-108.24" *)
stderr:
[25 tool calls and 89 minutes left]
```

</details>

### Tool call 6

```bash
cat /opt/oss-cad-suite/share/yosys/lattice/brams_16kd.txt; sed -n '1,220p' /opt/oss-cad-suite/share/yosys/lattice/brams_map_16kd.v; grep -E 'WRBE|WR_EN|emulat|Making|soft|read port|transpar' memtest.log | tail -30
```

<details>
<summary>Output (276 lines, click to open)</summary>

```text
[exit code 0]
ram block $__DP16KD_ {
	abits 14;
	widths 1 2 4 9 18 per_port;
	byte 9;
	cost 128;
	init no_undef;
	port srsw "A" "B" {
		clock anyedge;
		clken;
		wrbe_separate;
		portoption "WRITEMODE" "NORMAL" {
			rdwr no_change;
		}
		portoption "WRITEMODE" "WRITETHROUGH" {
			rdwr new;
		}
		portoption "WRITEMODE" "READBEFOREWRITE" {
			rdwr old;
		}
		option "RESETMODE" "SYNC" {
			rdsrst zero ungated block_wr;
		}
		option "RESETMODE" "ASYNC" {
			rdarst zero;
		}
		rdinit zero;
	}
}

ram block $__PDPW16KD_ {
	abits 14;
	widths 1 2 4 9 18 36 per_port;
	byte 9;
	cost 128;
	init no_undef;
	port sr "R" {
		clock anyedge;
		clken;
		option "RESETMODE" "SYNC" {
			rdsrst zero ungated;
		}
		option "RESETMODE" "ASYNC" {
			rdarst zero;
		}
		rdinit zero;
	}
	port sw "W" {
		width 36;
		clock anyedge;
		clken;
	}
}
module $__DP16KD_ (...);

parameter INIT = 0;
parameter OPTION_RESETMODE = "SYNC";

parameter PORT_A_WIDTH = 18;
parameter PORT_A_WR_BE_WIDTH = 2;
parameter PORT_A_CLK_POL = 1;
parameter PORT_A_OPTION_WRITEMODE = "NORMAL";

input PORT_A_CLK;
input PORT_A_CLK_EN;
input PORT_A_WR_EN;
input PORT_A_RD_SRST;
input PORT_A_RD_ARST;
input [13:0] PORT_A_ADDR;
input [PORT_A_WR_BE_WIDTH-1:0] PORT_A_WR_BE;
input [PORT_A_WIDTH-1:0] PORT_A_WR_DATA;
output [PORT_A_WIDTH-1:0] PORT_A_RD_DATA;

parameter PORT_B_WIDTH = 18;
parameter PORT_B_WR_BE_WIDTH = 2;
parameter PORT_B_CLK_POL = 1;
parameter PORT_B_OPTION_WRITEMODE = "NORMAL";

input PORT_B_CLK;
input PORT_B_CLK_EN;
input PORT_B_WR_EN;
input PORT_B_RD_SRST;
input PORT_B_RD_ARST;
input [13:0] PORT_B_ADDR;
input [PORT_B_WR_BE_WIDTH-1:0] PORT_B_WR_BE;
input [PORT_B_WIDTH-1:0] PORT_B_WR_DATA;
output [PORT_B_WIDTH-1:0] PORT_B_RD_DATA;

function [319:0] init_slice;
	input integer idx;
	integer i, j;
	init_slice = 0;
	for (i = 0; i < 16; i = i + 1) begin
		init_slice[i*20+:18] = INIT[(idx * 16 + i) * 18+:18];
	end
endfunction

wire [17:0] DOA;
wire [17:0] DOB;
wire [17:0] DIA = PORT_A_WR_DATA;
wire [17:0] DIB = PORT_B_WR_DATA;

assign PORT_A_RD_DATA = DOA;
assign PORT_B_RD_DATA = DOB;

DP16KD #(
	.INITVAL_00(init_slice('h00)),
	.INITVAL_01(init_slice('h01)),
	.INITVAL_02(init_slice('h02)),
	.INITVAL_03(init_slice('h03)),
	.INITVAL_04(init_slice('h04)),
	.INITVAL_05(init_slice('h05)),
	.INITVAL_06(init_slice('h06)),
	.INITVAL_07(init_slice('h07)),
	.INITVAL_08(init_slice('h08)),
	.INITVAL_09(init_slice('h09)),
	.INITVAL_0A(init_slice('h0a)),
	.INITVAL_0B(init_slice('h0b)),
	.INITVAL_0C(init_slice('h0c)),
	.INITVAL_0D(init_slice('h0d)),
	.INITVAL_0E(init_slice('h0e)),
	.INITVAL_0F(init_slice('h0f)),
	.INITVAL_10(init_slice('h10)),
	.INITVAL_11(init_slice('h11)),
	.INITVAL_12(init_slice('h12)),
	.INITVAL_13(init_slice('h13)),
	.INITVAL_14(init_slice('h14)),
	.INITVAL_15(init_slice('h15)),
	.INITVAL_16(init_slice('h16)),
	.INITVAL_17(init_slice('h17)),
	.INITVAL_18(init_slice('h18)),
	.INITVAL_19(init_slice('h19)),
	.INITVAL_1A(init_slice('h1a)),
	.INITVAL_1B(init_slice('h1b)),
	.INITVAL_1C(init_slice('h1c)),
	.INITVAL_1D(init_slice('h1d)),
	.INITVAL_1E(init_slice('h1e)),
	.INITVAL_1F(init_slice('h1f)),
	.INITVAL_20(init_slice('h20)),
	.INITVAL_21(init_slice('h21)),
	.INITVAL_22(init_slice('h22)),
	.INITVAL_23(init_slice('h23)),
	.INITVAL_24(init_slice('h24)),
	.INITVAL_25(init_slice('h25)),
	.INITVAL_26(init_slice('h26)),
	.INITVAL_27(init_slice('h27)),
	.INITVAL_28(init_slice('h28)),
	.INITVAL_29(init_slice('h29)),
	.INITVAL_2A(init_slice('h2a)),
	.INITVAL_2B(init_slice('h2b)),
	.INITVAL_2C(init_slice('h2c)),
	.INITVAL_2D(init_slice('h2d)),
	.INITVAL_2E(init_slice('h2e)),
	.INITVAL_2F(init_slice('h2f)),
	.INITVAL_30(init_slice('h30)),
	.INITVAL_31(init_slice('h31)),
	.INITVAL_32(init_slice('h32)),
	.INITVAL_33(init_slice('h33)),
	.INITVAL_34(init_slice('h34)),
	.INITVAL_35(init_slice('h35)),
	.INITVAL_36(init_slice('h36)),
	.INITVAL_37(init_slice('h37)),
	.INITVAL_38(init_slice('h38)),
	.INITVAL_39(init_slice('h39)),
	.INITVAL_3A(init_slice('h3a)),
	.INITVAL_3B(init_slice('h3b)),
	.INITVAL_3C(init_slice('h3c)),
	.INITVAL_3D(init_slice('h3d)),
	.INITVAL_3E(init_slice('h3e)),
	.INITVAL_3F(init_slice('h3f)),
	.DATA_WIDTH_A(PORT_A_WIDTH),
	.DATA_WIDTH_B(PORT_B_WIDTH),
	.REGMODE_A("NOREG"),
	.REGMODE_B("NOREG"),
	.RESETMODE(OPTION_RESETMODE),
	.ASYNC_RESET_RELEASE(OPTION_RESETMODE),
	.CSDECODE_A("0b000"),
	.CSDECODE_B("0b000"),
	.CLKAMUX(PORT_A_CLK_POL ? "CLKA" : "INV"),
	.CLKBMUX(PORT_B_CLK_POL ? "CLKB" : "INV"),
	.WRITEMODE_A(PORT_A_OPTION_WRITEMODE),
	.WRITEMODE_B(PORT_B_OPTION_WRITEMODE),
	.GSR("AUTO")
) _TECHMAP_REPLACE_ (
	.CLKA(PORT_A_CLK),
	.WEA(PORT_A_WIDTH == 18 ? PORT_A_WR_EN : (PORT_A_WR_EN | PORT_A_WR_BE[0])),
	.CEA(PORT_A_CLK_EN),
	.OCEA(1'b1),
	.RSTA(OPTION_RESETMODE == "SYNC" ? PORT_A_RD_SRST : PORT_A_RD_ARST),
	.CSA0(1'b0),
	.CSA1(1'b0),
	.CSA2(1'b0),
	.ADA0(PORT_A_WIDTH == 18 ? PORT_A_WR_BE[0] : PORT_A_ADDR[0]),
	.ADA1(PORT_A_WIDTH == 18 ? PORT_A_WR_BE[1] : PORT_A_ADDR[1]),
	.ADA2(PORT_A_ADDR[2]),
	.ADA3(PORT_A_ADDR[3]),
	.ADA4(PORT_A_ADDR[4]),
	.ADA5(PORT_A_ADDR[5]),
	.ADA6(PORT_A_ADDR[6]),
	.ADA7(PORT_A_ADDR[7]),
	.ADA8(PORT_A_ADDR[8]),
	.ADA9(PORT_A_ADDR[9]),
	.ADA10(PORT_A_ADDR[10]),
	.ADA11(PORT_A_ADDR[11]),
	.ADA12(PORT_A_ADDR[12]),
	.ADA13(PORT_A_ADDR[13]),
	.DIA0(DIA[0]),
	.DIA1(DIA[1]),
	.DIA2(DIA[2]),
	.DIA3(DIA[3]),
	.DIA4(DIA[4]),
	.DIA5(DIA[5]),
	.DIA6(DIA[6]),
	.DIA7(DIA[7]),
	.DIA8(DIA[8]),
	.DIA9(DIA[9]),
	.DIA10(DIA[10]),
	.DIA11(DIA[11]),
	.DIA12(DIA[12]),
	.DIA13(DIA[13]),
	.DIA14(DIA[14]),
	.DIA15(DIA[15]),
	.DIA16(DIA[16]),
	.DIA17(DIA[17]),
	.DOA0(DOA[0]),
	.DOA1(DOA[1]),
	.DOA2(DOA[2]),
	.DOA3(DOA[3]),
	.DOA4(DOA[4]),
	.DOA5(DOA[5]),
	.DOA6(DOA[6]),
	.DOA7(DOA[7]),
	.DOA8(DOA[8]),
	.DOA9(DOA[9]),
	.DOA10(DOA[10]),
	.DOA11(DOA[11]),
	.DOA12(DOA[12]),
	.DOA13(DOA[13]),
	.DOA14(DOA[14]),
	.DOA15(DOA[15]),
	.DOA16(DOA[16]),
	.DOA17(DOA[17]),

	.CLKB(PORT_B_CLK),
	.WEB(PORT_B_WIDTH == 18 ? PORT_B_WR_EN : (PORT_B_WR_EN | PORT_B_WR_BE[0])),
	.CEB(PORT_B_CLK_EN),
	.OCEB(1'b1),
	.RSTB(OPTION_RESETMODE == "SYNC" ? PORT_B_RD_SRST : PORT_B_RD_ARST),
	.CSB0(1'b0),
	.CSB1(1'b0),
	.CSB2(1'b0),
	.ADB0(PORT_B_WIDTH == 18 ? PORT_B_WR_BE[0] : PORT_B_ADDR[0]),
	.ADB1(PORT_B_WIDTH == 18 ? PORT_B_WR_BE[1] : PORT_B_ADDR[1]),
	.ADB2(PORT_B_ADDR[2]),
	.ADB3(PORT_B_ADDR[3]),
	.ADB4(PORT_B_ADDR[4]),
	.ADB5(PORT_B_ADDR[5]),
	.ADB6(PORT_B_ADDR[6]),
	.ADB7(PORT_B_ADDR[7]),
	.ADB8(PORT_B_ADDR[8]),
	.ADB9(PORT_B_ADDR[9]),
	.ADB10(PORT_B_ADDR[10]),
	.ADB11(PORT_B_ADDR[11]),
	.ADB12(PORT_B_ADDR[12]),
	.ADB13(PORT_B_ADDR[13]),
	.DIB0(DIB[0]),
	.DIB1(DIB[1]),
	.DIB2(DIB[2]),
	.DIB3(DIB[3]),
	.DIB4(DIB[4]),
	.DIB5(DIB[5]),
	.DIB6(DIB[6]),
	.DIB7(DIB[7]),
Generating RTLIL representation for module `\_90_soft_mul'.
stderr:
[24 tool calls and 89 minutes left]
```

</details>

### Tool call 7

```bash
grep -E '\.DATA_WIDTH|\.REGMODE|\.WEA|\.WEB|\.CLKA|\.CLKB|\.ADA|\.ADB|\.CEA|\.CEB' memtest.v | tail -50; grep -n 'PDPW\|_TECHMAP_FAIL_\|DP16KD #' /opt/oss-cad-suite/share/yosys/lattice/brams_map_16kd.v; grep -n 'emul\|sat\|port\|transparency' memtest.log | tail -50; grep -n 'mapping memory' memtest.log
```

<details>
<summary>Output (67 lines, click to open)</summary>

```text
[exit code 0]
    .CLKAMUX("CLKA"),
    .CLKBMUX("CLKB"),
    .DATA_WIDTH_A(32'd36),
    .DATA_WIDTH_B(32'd36),
    .REGMODE_A("NOREG"),
    .REGMODE_B("NOREG"),
    .ADA0(w__en_TRELLIS_FF_DI_Q[0]),
    .ADA1(w__en_TRELLIS_FF_DI_Q[0]),
    .ADA10(\mem.0.0_ADA8 [0]),
    .ADA11(\mem.0.0_ADA6 [1]),
    .ADA12(\mem.0.0_ADA5 [0]),
    .ADA13(1'h0),
    .ADA2(w__en_TRELLIS_FF_DI_1_Q[0]),
    .ADA3(w__en_TRELLIS_FF_DI_1_Q[0]),
    .ADA4(1'h0),
    .ADA5(\mem.0.0_ADA5 [1]),
    .ADA6(\mem.0.0_ADA6 [0]),
    .ADA7(\mem.0.0_ADA9 [1]),
    .ADA8(\mem.0.0_ADA8 [1]),
    .ADA9(\mem.0.0_ADA9 [0]),
    .ADB0(1'h0),
    .ADB1(1'h0),
    .ADB10(r__addr[5]),
    .ADB11(r__addr[6]),
    .ADB12(r__addr[7]),
    .ADB13(1'h0),
    .ADB2(1'h0),
    .ADB3(1'h0),
    .ADB4(1'h0),
    .ADB5(r__addr[0]),
    .ADB6(r__addr[1]),
    .ADB7(r__addr[2]),
    .ADB8(r__addr[3]),
    .ADB9(r__addr[4]),
    .CEA(1'h1),
    .CEB(r__en),
    .CLKA(clk),
    .CLKB(clk),
    .WEA(1'h1),
    .WEB(1'h0)
53:DP16KD #(
254:module $__PDPW16KD_ (...);
293:DP16KD #(
148:Found and reported 0 problems.
154:2.8. Executing DEMINOUT pass (demote inout ports to input or output).
161:Found and reported 0 problems.
181:Removed 0 multiplexer ports.
237:Removed 0 multiplexer ports.
327:Removed 0 multiplexer ports.
368:2.26.8. Executing OPT_MEM_WIDEN pass (optimize memories where all ports are wide).
439:Removed 0 multiplexer ports.
490:Generating RTLIL representation for module `$input_port'.
530:2.36. Executing DFFLEGALIZE pass (convert FFs and LATCHes to types supported by the target).
637:Found and reported 0 problems.
691:Generating RTLIL representation for module `$input_port'.
706:Removed 0 multiplexer ports.
953:        8 ports
954:       85 port bits
974:        8 ports
975:       85 port bits
988:Found and reported 0 problems.
1000:        8 ports
1001:       85 port bits
380:mapping memory top.mem via $__PDPW16KD_
stderr:
[23 tool calls and 89 minutes left]
```

</details>

### Tool call 8

```bash
cat > core.py <<'PY'
from amaranth.hdl import Cat, Elaboratable, Module, Mux, Signal, signed
from amaranth.lib.memory import Memory
N_SPINS=256
FXP_W=16
C0_FRAC=12
FXP_FRAC=14
PUMP_FRAC=30
J_COUNT=N_SPINS*N_SPINS
H_COUNT=N_SPINS
class SBCore(Elaboratable):
    def __init__(self):
        self.start=Signal()
        self.n_spins=Signal(range(N_SPINS+1))
        self.n_steps=Signal(16)
        self.n_restarts=Signal(8)
        self.seed=Signal(32)
        self.dt=Signal(signed(FXP_W))
        self.c0=Signal(signed(FXP_W))
        self.delta=Signal(signed(FXP_W))
        self.a_step=Signal(signed(32))
        self.ld_target=Signal()
        self.ld_index=Signal(17)
        self.ld_data=Signal(signed(FXP_W))
        self.ld_en=Signal()
        self.done=Signal()
        self.busy=Signal()
        self.spins=Signal(N_SPINS)
        self.best_energy=Signal(signed(32))
        self.cycles=Signal(32)

    def elaborate(self, platform):
        m = Module()
        from amaranth import Const

        # Internal x and y have 16 fractional bits. The pump retains all
        # 30 fractional bits and has headroom for all 65535 increments.
        XF = 16
        XW = 18
        YW = 54
        ONE = 1 << XF

        def delay(value, clocks, name, reset_less=True):
            for k in range(clocks):
                q = Signal(value.shape(), name=f"{name}_{k}",
                           reset_less=reset_less)
                m.d.sync += q.eq(value)
                value = q
            return value

        def multiply(a, b, name):
            # Registered 18x18-or-smaller products followed by a registered
            # adder tree. There is no long combinational wide multiplier.
            if len(a) < len(b):
                a, b = b, a
            assert len(b) <= 18
            width = len(a) + len(b)
            terms = []
            offset = 0
            while len(a) - offset > 18:
                limb = Cat(a[offset:offset + 17], Const(0, 1)).as_signed()
                p = Signal(signed(18 + len(b)), name=f"{name}_p{offset}",
                           reset_less=True)
                m.d.sync += p.eq(limb * b)
                terms.append((p, offset))
                offset += 17
            limb = a[offset:].as_signed()
            p = Signal(signed(len(limb) + len(b)),
                       name=f"{name}_p{offset}", reset_less=True)
            m.d.sync += p.eq(limb * b)
            terms.append((p, offset))
            level = []
            for p, offset in terms:
                q = Signal(signed(width), name=f"{name}_shift{offset}")
                m.d.comb += q.eq(p << offset)
                level.append(q)
            latency = 1
            while len(level) > 1:
                nxt = []
                for k in range(0, len(level), 2):
                    q = Signal(signed(width), name=f"{name}_s{latency}_{k}",
                               reset_less=True)
                    if k + 1 < len(level):
                        m.d.sync += q.eq(level[k] + level[k + 1])
                    else:
                        m.d.sync += q.eq(level[k])
                    nxt.append(q)
                level = nxt
                latency += 1
            return level[0], latency

        active_n = Signal(9)
        steps = Signal(16)
        restarts = Signal(8)
        dt = Signal(signed(16))
        c0 = Signal(signed(16))
        delta = Signal(signed(16))
        a_step = Signal(signed(32))
        pump = Signal(signed(48))
        spring = Signal(signed(49))
        active_mask = Signal(N_SPINS)
        signs = Signal(N_SPINS)
        next_signs = Signal(N_SPINS)
        step_no = Signal(16)
        restart_no = Signal(8)
        have_best = Signal()

        scan_en = Signal()
        scan_row = Signal(8)
        scan_energy = Signal()
        m.d.comb += scan_en.eq(0)

        # Two adjacent columns per 32-bit bank. A 16-bit write enable
        # preserves the other column, even for isolated/out-of-order pushes.
        # ECP5 uses 128 DP16KD blocks for these 128 wide banks, not 256.
        j_reads = []
        for bank in range(N_SPINS // 2):
            mem = Memory(shape=32, depth=N_SPINS, init=[],
                         attrs={"ram_style": "block"})
            m.submodules[f"j_{bank}"] = mem
            wp = mem.write_port(granularity=16)
            rp = mem.read_port()
            select = (self.ld_en & ~self.ld_target &
                      (self.ld_index < J_COUNT) &
                      (self.ld_index[1:8] == bank))
            m.d.comb += [
                wp.addr.eq(self.ld_index[8:16]),
                wp.data.eq(Cat(self.ld_data, self.ld_data)),
                wp.en.eq(Cat(select & ~self.ld_index[0],
                             select & self.ld_index[0])),
                rp.addr.eq(scan_row), rp.en.eq(scan_en),
            ]
            j_reads.append(rp)

        hm = Memory(shape=signed(16), depth=H_COUNT, init=[],
                    attrs={"ram_style": "block"})
        xm = Memory(shape=signed(XW), depth=N_SPINS, init=[],
                    attrs={"ram_style": "block"})
        ym = Memory(shape=signed(YW), depth=N_SPINS, init=[],
                    attrs={"ram_style": "block"})
        m.submodules.h_memory = hm
        m.submodules.x_memory = xm
        m.submodules.y_memory = ym
        hw, hr = hm.write_port(), hm.read_port()
        xw, xr = xm.write_port(), xm.read_port()
        yw, yr = ym.write_port(), ym.read_port()
        m.d.comb += [
            hw.addr.eq(self.ld_index[:8]), hw.data.eq(self.ld_data),
            hw.en.eq(self.ld_en & self.ld_target &
                     (self.ld_index < H_COUNT)),
        ]

        # Matrix scan: one entire row each clock. Tag: row[7:0], last,
        # energy_mode, valid. The sign vector is frozen throughout a step.
        tag_in = Cat(scan_row, scan_row == (active_n - 1),
                     scan_energy, scan_en)
        matrix_tag = delay(tag_in, 1, "j_read_tag", False)
        terms = []
        for j in range(N_SPINS):
            v = j_reads[j // 2].data[16 * (j % 2):16 * (j % 2 + 1)].as_signed()
            t = Signal(signed(17), name=f"j_term_{j}", reset_less=True)
            m.d.sync += t.eq(Mux(active_mask[j], Mux(signs[j], v, -v), 0))
            terms.append(t)
        matrix_tag = delay(matrix_tag, 1, "j_term_tag", False)
        width = 17
        level_no = 0
        while len(terms) > 1:
            width += 1
            reduced = []
            for j in range(0, len(terms), 2):
                t = Signal(signed(width), name=f"j_sum_{level_no}_{j // 2}",
                           reset_less=True)
                m.d.sync += t.eq(terms[j] + terms[j + 1])
                reduced.append(t)
            terms = reduced
            matrix_tag = delay(matrix_tag, 1, f"j_sum_tag_{level_no}", False)
            level_no += 1
        # 25 signed bits are required, including +256*32768.
        row_sum = delay(terms[0], 1, "row_sum")
        row_tag = delay(matrix_tag, 1, "row_tag", False)
        for rp in (hr, xr, yr):
            m.d.comb += [rp.addr.eq(matrix_tag[:8]), rp.en.eq(matrix_tag[10])]

        # First arithmetic stage, aligned with synchronous x/y/h reads.
        field = Signal(signed(25), reset_less=True)
        x = Signal(signed(XW), reset_less=True)
        y = Signal(signed(YW), reset_less=True)
        tag = Signal(10)
        m.d.sync += [field.eq(row_sum + hr.data), x.eq(xr.data), y.eq(yr.data),
                     tag.eq(Cat(row_tag[:9], row_tag[10] & ~row_tag[9]))]

        cp, cl = multiply(field, c0, "coupling_scale")
        sp, sl = multiply(x, spring, "spring_force")
        latency = max(cl, sl)
        cp = delay(cp, latency - cl, "coupling_align")
        sp = delay(sp, latency - sl, "spring_align")
        x = delay(x, latency, "force_x")
        y = delay(y, latency, "force_y")
        tag = delay(tag, latency, "force_tag", False)

        force = Signal(signed(38), reset_less=True)
        m.d.sync += force.eq((cp >> (FXP_FRAC + C0_FRAC - XF)) -
                             (sp >> PUMP_FRAC))
        x = delay(x, 1, "force_sub_x")
        y = delay(y, 1, "force_sub_y")
        tag = delay(tag, 1, "force_sub_tag", False)
        dy, latency = multiply(force, dt, "force_dt")
        x = delay(x, latency, "dy_x")
        y = delay(y, latency, "dy_y")
        tag = delay(tag, latency, "dy_tag", False)

        new_y = Signal(signed(YW), reset_less=True)
        m.d.sync += new_y.eq(y + (dy >> FXP_FRAC))
        x = delay(x, 1, "new_y_x")
        tag = delay(tag, 1, "new_y_tag", False)
        yd, latency = multiply(new_y, delta, "y_delta")
        x = delay(x, latency, "yd_x")
        y = delay(new_y, latency, "yd_y")
        tag = delay(tag, latency, "yd_tag", False)
        velocity = Signal(signed(YW + 16 - FXP_FRAC))
        m.d.comb += velocity.eq(yd >> FXP_FRAC)
        dx, latency = multiply(velocity, dt, "velocity_dt")
        x = delay(x, latency, "dx_x")
        y = delay(y, latency, "dx_y")
        tag = delay(tag, latency, "dx_tag", False)

        candidate = Signal(signed(YW + 2 * (16 - FXP_FRAC) + 1),
                           reset_less=True)
        m.d.sync += candidate.eq(x + (dx >> FXP_FRAC))
        y = delay(y, 1, "wall_y")
        wb_tag = delay(tag, 1, "wall_tag", False)
        wall = (candidate > ONE) | (candidate < -ONE)
        clipped_x = Signal(signed(XW))
        m.d.comb += [
            clipped_x.eq(Mux(candidate > ONE, ONE,
                             Mux(candidate < -ONE, -ONE, candidate))),
            xw.en.eq(wb_tag[9]), xw.addr.eq(wb_tag[:8]), xw.data.eq(clipped_x),
            yw.en.eq(wb_tag[9]), yw.addr.eq(wb_tag[:8]),
            yw.data.eq(Mux(wall, 0, y)),
        ]
        with m.If(wb_tag[9]):
            m.d.sync += next_signs.bit_select(wb_tag[:8], 1).eq(candidate >= 0)

        # E = -1/2 sum_i s_i (sum_j J_ij s_j + 2 h_i).
        # The symmetric, zero-diagonal J makes this exactly the requested
        # upper-triangle energy. The factor-two accumulator is 34 bits.
        e_field = Signal(signed(26), reset_less=True)
        e_sign = Signal(reset_less=True)
        e_tag = Signal(2)
        m.d.sync += [
            e_field.eq(row_sum + (hr.data << 1)),
            e_sign.eq(signs.bit_select(row_tag[:8], 1)),
            e_tag.eq(Cat(row_tag[8], row_tag[10] & row_tag[9])),
        ]
        e_term = Signal(signed(27), reset_less=True)
        m.d.sync += e_term.eq(Mux(e_sign, -e_field, e_field))
        e_tag = delay(e_tag, 1, "energy_tag", False)
        e_acc = Signal(signed(34))
        evaluated_energy = Signal(signed(32))
        with m.If(e_tag[1]):
            m.d.sync += e_acc.eq(e_acc + e_term)
            with m.If(e_tag[0]):
                m.d.sync += evaluated_energy.eq((e_acc + e_term) >> 1)

        # Rejection sampling gives uniform representable Q16 values in
        # [-floor(0.1*2^16), +floor(0.1*2^16)]. Two samples per accepted word.
        rng = Signal(32)
        r1, r2, r3 = Signal(32), Signal(32), Signal(32)
        m.d.comb += [r1.eq(rng ^ (rng << 13)), r2.eq(r1 ^ (r1 >> 17)),
                     r3.eq(r2 ^ (r2 << 5))]
        init_row = Signal(8)
        rx, ry = r3[:14], r3[16:30]
        init_x, init_y = Signal(signed(XW)), Signal(signed(XW))
        m.d.comb += [init_x.eq(Cat(rx, Const(0, 1)).as_signed() - 6553),
                     init_y.eq(Cat(ry, Const(0, 1)).as_signed() - 6553)]

        with m.If(self.busy):
            m.d.sync += self.cycles.eq(self.cycles + 1)

        with m.FSM(name="controller"):
            with m.State("IDLE"):
                with m.If(self.start):
                    m.d.sync += [
                        self.busy.eq(1), self.done.eq(0), self.cycles.eq(0),
                        self.spins.eq(0), self.best_energy.eq(0), have_best.eq(0),
                        active_n.eq(Mux(self.n_spins > N_SPINS,
                                        N_SPINS, self.n_spins)),
                        steps.eq(self.n_steps), restarts.eq(self.n_restarts),
                        dt.eq(self.dt), c0.eq(self.c0), delta.eq(self.delta),
                        a_step.eq(self.a_step), pump.eq(0), step_no.eq(0),
                        restart_no.eq(0), signs.eq(0), next_signs.eq(0),
                        init_row.eq(0),
                        rng.eq(Mux(self.seed == 0, 0x6D2B79F5, self.seed)),
                    ]
                    for j in range(N_SPINS):
                        m.d.sync += active_mask[j].eq(j < self.n_spins)
                    with m.If((self.n_spins == 0) | (self.n_restarts == 0)):
                        m.next = "EMPTY"
                    with m.Else():
                        m.next = "INIT"
            with m.State("EMPTY"):
                m.d.sync += [self.busy.eq(0), self.done.eq(1)]
                m.next = "IDLE"
            with m.State("INIT"):
                m.d.sync += rng.eq(r3)
                with m.If((rx < 13107) & (ry < 13107)):
                    m.d.comb += [xw.en.eq(1), xw.addr.eq(init_row), xw.data.eq(init_x),
                                 yw.en.eq(1), yw.addr.eq(init_row), yw.data.eq(init_y)]
                    m.d.sync += signs.bit_select(init_row, 1).eq(init_x >= 0)
                    with m.If(init_row == active_n - 1):
                        with m.If(steps == 0):
                            m.next = "ENERGY_BEGIN"
                        with m.Else():
                            m.next = "STEP_BEGIN"
                    with m.Else():
                        m.d.sync += init_row.eq(init_row + 1)
            with m.State("STEP_BEGIN"):
                m.d.sync += [scan_row.eq(0), scan_energy.eq(0),
                             spring.eq((delta << (PUMP_FRAC - FXP_FRAC)) - pump)]
                m.next = "SCAN"
            with m.State("ENERGY_BEGIN"):
                m.d.sync += [scan_row.eq(0), scan_energy.eq(1), e_acc.eq(0)]
                m.next = "SCAN"
            with m.State("SCAN"):
                m.d.comb += scan_en.eq(1)
                with m.If(scan_row == active_n - 1):
                    with m.If(scan_energy):
                        m.next = "ENERGY_DRAIN"
                    with m.Else():
                        m.next = "STEP_DRAIN"
                with m.Else():
                    m.d.sync += scan_row.eq(scan_row + 1)
            with m.State("STEP_DRAIN"):
                with m.If(wb_tag[9] & wb_tag[8]):
                    m.next = "STEP_END"
            with m.State("STEP_END"):
                # Last sign write has completed before swapping snapshots.
                m.d.sync += [signs.eq(next_signs), pump.eq(pump + a_step),
                             step_no.eq(step_no + 1)]
                with m.If(step_no + 1 >= steps):
                    m.next = "ENERGY_BEGIN"
                with m.Else():
                    m.next = "STEP_BEGIN"
            with m.State("ENERGY_DRAIN"):
                with m.If(e_tag[1] & e_tag[0]):
                    m.next = "CHECK"
            with m.State("CHECK"):
                with m.If(~have_best | (evaluated_energy < self.best_energy)):
                    m.d.sync += [self.best_energy.eq(evaluated_energy),
                                 self.spins.eq(signs & active_mask), have_best.eq(1)]
                with m.If(restart_no + 1 >= restarts):
                    m.d.sync += [self.done.eq(1), self.busy.eq(0)]
                    m.next = "IDLE"
                with m.Else():
                    m.d.sync += [restart_no.eq(restart_no + 1), init_row.eq(0),
                                 step_no.eq(0), pump.eq(0), signs.eq(0), next_signs.eq(0)]
                    m.next = "INIT"
        return m

if __name__ == '__main__':
    from amaranth.back import rtlil
    import time
    c=SBCore()
    t=time.time()
    open('core.il','w').write(rtlil.convert(c,ports=[getattr(c,n) for n in ('start n_spins n_steps n_restarts seed dt c0 delta a_step ld_target ld_index ld_data ld_en done busy spins best_energy cycles').split()]))
    print('RTLIL generation seconds:',time.time()-t)
PY
python3 core.py
/usr/bin/time -v yosys -Q -T -p 'read_rtlil core.il; synth_ecp5 -top top -json core.json; stat' > synth.log 2>&1
tail -65 synth.log
```

Output:

```text
[exit code 0]
RTLIL generation seconds: 2.41615629196167
/tmp/.51aa993fb6d24945a78773e84d66a93d.sh: line 369: /usr/bin/time: No such file or directory
stderr:
[22 tool calls and 89 minutes left]
```

### Tool call 9

```bash
cat > test_core.py <<'PY'
import time
import numpy as np
from amaranth.sim import Simulator
from core import SBCore

def xorshift(x):
    x ^= (x << 13) & 0xffffffff
    x ^= x >> 17
    x ^= (x << 5) & 0xffffffff
    return x

def reference(J,h,n,steps,restarts,dt,c0,delta,a_step,seed):
    if n == 0 or restarts == 0: return 0,0,[]
    r=seed or 0x6D2B79F5
    best=None
    history=[]
    J=J[:n,:n].astype(np.int64);h=h[:n].astype(np.int64)
    for restart in range(restarts):
        x=[];y=[]
        while len(x)<n:
            r=xorshift(r)
            rx=r&16383;ry=(r>>16)&16383
            if rx<13107 and ry<13107:
                x.append(rx-6553);y.append(ry-6553)
        a=0
        for step in range(steps):
            s=np.array([1 if v>=0 else -1 for v in x],dtype=np.int64)
            field=(J @ s+h).tolist()
            nx=[];ny=[]
            for i in range(n):
                f=((field[i]*c0)>>10)-((x[i]*((delta<<16)-a))>>30)
                yy=y[i]+((f*dt)>>14)
                xx=x[i]+((((yy*delta)>>14)*dt)>>14)
                if xx>65536: xx=65536;yy=0
                elif xx< -65536: xx= -65536;yy=0
                nx.append(xx);ny.append(yy)
            x,y=nx,ny;a+=a_step
        s=np.array([1 if v>=0 else -1 for v in x],dtype=np.int64)
        e=int(-sum(J[i,j]*s[i]*s[j] for i in range(n) for j in range(i+1,n))-h@s)
        bits=sum((1<<i) for i in range(n) if s[i]>0)
        history.append((e,bits))
        if best is None or e<best[0]:best=(e,bits)
    return *best,history

rng=np.random.default_rng(123)
J=rng.integers(-32768,32768,size=(256,256),dtype=np.int64)
J=np.triu(J,1);J=J+J.T
h=rng.integers(-32768,32768,size=256,dtype=np.int64)
cases=[
 dict(n=1,steps=0,restarts=3,dt=1000,c0=300,delta=16384,a_step=1<<23,seed=1),
 dict(n=1,steps=5,restarts=2,dt=1000,c0=300,delta=16384,a_step=1<<23,seed=2),
 dict(n=2,steps=10,restarts=3,dt=1638,c0=4096,delta=16384,a_step=1<<26,seed=3),
 dict(n=7,steps=11,restarts=5,dt=8192,c0=32767,delta=30000,a_step=2147483647,seed=0),
 dict(n=13,steps=9,restarts=4,dt=-29500,c0=-29000,delta=-21000,a_step=-2147483648,seed=1234),
 dict(n=65,steps=12,restarts=3,dt=1638,c0=800,delta=16384,a_step=1<<26,seed=12),
 dict(n=129,steps=5,restarts=3,dt=1638,c0=500,delta=16384,a_step=1<<27,seed=15),
 dict(n=256,steps=15,restarts=3,dt=1600,c0=55,delta=16384,a_step=1<<25,seed=99),
 dict(n=256,steps=0,restarts=8,dt=1638,c0=500,delta=16384,a_step=1<<27,seed=9),
 dict(n=0,steps=4,restarts=3,dt=1638,c0=800,delta=16384,a_step=1<<26,seed=11),
 dict(n=3,steps=4,restarts=0,dt=1638,c0=800,delta=16384,a_step=1<<26,seed=11),
 dict(n=256,steps=1,restarts=2,dt=32767,c0=32767,delta=32767,a_step=2147483647,seed=10),
]

t0=time.time();c=SBCore();sim=Simulator(c);sim.add_clock(1e-6)
async def bench(ctx):
    for target,data in ((0,J.ravel()),(1,h)):
        ctx.set(c.ld_target,target);ctx.set(c.ld_en,1)
        for index,value in enumerate(data):
            ctx.set(c.ld_index,index);ctx.set(c.ld_data,int(value));await ctx.tick()
        # An out-of-range push must not overwrite address zero.
        ctx.set(c.ld_index,len(data));ctx.set(c.ld_data,1234);await ctx.tick()
    ctx.set(c.ld_en,0)
    for tc,p in enumerate(cases):
        for key,value in p.items():
            ctx.set(getattr(c,{'n':'n_spins','steps':'n_steps','restarts':'n_restarts'}.get(key,key)),value)
        ee,eb,hist=reference(J,h,**p)
        ctx.set(c.start,1);await ctx.tick();ctx.set(c.start,0)
        assert ctx.get(c.busy) and not ctx.get(c.done)
        count=0
        while not ctx.get(c.done):
            await ctx.tick();count+=1
            assert count<100000
        e=ctx.get(c.best_energy);b=ctx.get(c.spins)
        assert count==ctx.get(c.cycles),(count,ctx.get(c.cycles))
        assert not ctx.get(c.busy)
        assert (e,b)==(ee,eb),(tc,p,(e,hex(b)),(ee,hex(eb)),hist)
        print('PASS',tc,'n',p['n'],'steps',p['steps'],'restarts',p['restarts'],'cycles',count,'energy',e,flush=True)
        for k in range(3):
            await ctx.tick()
            assert ctx.get(c.done) and ctx.get(c.cycles)==count
    print('All tests passed, elapsed',time.time()-t0,flush=True)
sim.add_testbench(bench);sim.run()
PY
python3 - <<'PY'
import subprocess,time,concurrent.futures

def synth():
 t=time.time()
 with open('synth.log','w') as f:
  p=subprocess.run(['yosys','-Q','-T','-p','read_rtlil core.il; synth_ecp5 -top top -json core.json; stat'],stdout=f,stderr=subprocess.STDOUT)
 print('Synthesis exit',p.returncode,'seconds',time.time()-t,flush=True)
 print(open('synth.log').read()[-4500:],flush=True)
def sim():
 p=subprocess.run(['python3','-u','test_core.py'])
 print('Simulation exit',p.returncode,flush=True)
with concurrent.futures.ThreadPoolExecutor() as e:
 fs=[e.submit(synth),e.submit(sim)]
 for f in fs:f.result()
PY
```

<details>
<summary>Output (133 lines, click to open)</summary>

```text
[exit code 0]
Synthesis exit 0 seconds 29.65754270553589
k1.genblk1.lut1 (4 -> 0)
  Optimizing lut $abc$502654$lut$aiger$o85668.genblk1.genblk1.genblk1.genblk1.genblk1.lut1 (4 -> 0)
  Optimizing lut $auto$abc_ops_reintegrate.cc:772:reintegrate$506332.genblk1.genblk1.genblk1.genblk1.genblk1.genblk1.lut0 (4 -> 3)
  Optimizing lut $auto$abc_ops_reintegrate.cc:772:reintegrate$506350.genblk1.genblk1.genblk1.genblk1.genblk1.lut1 (4 -> 2)
  Optimizing lut $auto$abc_ops_reintegrate.cc:772:reintegrate$506353.genblk1.genblk1.genblk1.genblk1.genblk1.lut1 (4 -> 2)
  Optimizing lut $auto$abc_ops_reintegrate.cc:772:reintegrate$506768.genblk1.genblk1.genblk1.genblk1.genblk1.lut1 (4 -> 2)
  Optimizing lut $auto$abc_ops_reintegrate.cc:772:reintegrate$506771.genblk1.genblk1.genblk1.genblk1.genblk1.lut1 (4 -> 2)
  Optimizing lut $auto$abc_ops_reintegrate.cc:772:reintegrate$502917.genblk1.genblk1.genblk1.genblk1.genblk1.lut1 (4 -> 2)
  Optimizing lut $abc$502654$lut$aiger$o57640.genblk1.genblk1.genblk1.genblk1.genblk1.lut1 (4 -> 0)
  Optimizing lut $abc$502654$lut$aiger502653$38525.genblk1.genblk1.genblk1.genblk1.genblk1.lut0 (4 -> 0)
  Optimizing lut $abc$502654$lut$aiger$o85707.genblk1.genblk1.genblk1.genblk1.genblk1.lut1 (4 -> 0)
  Optimizing lut $abc$502654$lut$aiger502653$38490.genblk1.genblk1.genblk1.genblk1.genblk1.lut0 (4 -> 0)
  Optimizing lut $abc$502654$lut$aiger$o57748.genblk1.genblk1.genblk1.genblk1.genblk1.lut0 (4 -> 0)
  Optimizing lut $abc$502654$lut$aiger502653$38499.genblk1.genblk1.genblk1.genblk1.genblk1.genblk1.lut0 (4 -> 0)
  Optimizing lut $abc$502654$lut$aiger$o85701.genblk1.genblk1.genblk1.genblk1.genblk1.lut1 (4 -> 0)
  Optimizing lut $abc$502654$lut$aiger$o86385.genblk1.genblk1.genblk1.genblk1.genblk1.lut1 (4 -> 0)
  Optimizing lut $abc$502654$lut$aiger502653$38499.genblk1.genblk1.genblk1.genblk1.genblk1.genblk1.lut1 (4 -> 0)
  Optimizing lut $abc$502654$lut$aiger502653$40342.genblk1.genblk1.genblk1.genblk1.genblk1.lut1 (4 -> 0)
  Optimizing lut $abc$502654$lut$aiger502653$38482.genblk1.genblk1.genblk1.genblk1.genblk1.lut0 (4 -> 0)
  Optimizing lut $abc$502654$lut$aiger$o85710.genblk1.genblk1.genblk1.genblk1.genblk1.lut1 (4 -> 0)
  Optimizing lut $abc$502654$lut$aiger502653$36596.genblk1.genblk1.genblk1.genblk1.genblk1.lut0 (4 -> 0)
  Optimizing lut $abc$502654$lut$aiger$o57731.genblk1.genblk1.genblk1.genblk1.genblk1.lut0 (4 -> 3)
  Optimizing lut $abc$502654$lut$aiger502653$36642.genblk1.genblk1.genblk1.genblk1.genblk1.lut0 (4 -> 0)
  Optimizing lut $abc$502654$l
... [289 characters cut] ...
e top.
<suppressed ~61056 debug messages>

2.50. Executing HIERARCHY pass (managing design hierarchy).
Attribute `top' found on module `top'. Setting top module to top.

2.50.1. Analyzing design hierarchy..
Top module:  \top

2.50.2. Analyzing design hierarchy..
Top module:  \top
Removed 0 unused modules.

2.51. Printing statistics.

=== top ===

        +----------Local Count, excluding submodules.
        | 
    30343 wires
    61169 wire bits
    30343 public wires
    61169 public wire bits
       20 ports
      505 port bits
      148 cells
      132   DP16KD
       16   MULT18X18D
    31353 submodules
     5317   CCU2C
       16   L6MUX21
    11713   LUT4
      380   PFUMX
    13927   TRELLIS_FF

=== design hierarchy ===

        +----------Count including submodules.
        | 
      148 top

        +----------Count including submodules.
        | 
    30343 wires
    61169 wire bits
    30343 public wires
    61169 public wire bits
       20 ports
      505 port bits
        - memories
        - memory bits
        - processes
      148 cells
      132   DP16KD
       16   MULT18X18D
    31353 submodules
     5317   CCU2C
       16   L6MUX21
    11713   LUT4
      380   PFUMX
    13927   TRELLIS_FF

2.52. Executing CHECK pass (checking for obvious problems).
Checking module top...
Found and reported 0 problems.

2.53. Executing JSON backend.

3. Printing statistics.

=== top ===

        +----------Local Count, excluding submodules.
        | 
    30343 wires
    61169 wire bits
    30343 public wires
    61169 public wire bits
       20 ports
      505 port bits
    31501 cells
     5317   CCU2C
      132   DP16KD
       16   L6MUX21
    11713   LUT4
       16   MULT18X18D
      380   PFUMX
    13927   TRELLIS_FF


PASS 0 n 1 steps 0 restarts 3 cycles 51 energy -32718
PASS 1 n 1 steps 5 restarts 2 cycles 334 energy -32718
PASS 2 n 2 steps 10 restarts 3 cycles 992 energy -55574
PASS 3 n 7 steps 11 restarts 5 cycles 2147 energy -310187
PASS 4 n 13 steps 9 restarts 4 cycles 1709 energy -630518
PASS 5 n 65 steps 12 restarts 3 cycles 3928 energy -6258643
PASS 6 n 129 steps 5 restarts 3 cycles 3399 energy -14094195
PASS 7 n 256 steps 15 restarts 3 cycles 14851 energy -36632844
PASS 8 n 256 steps 0 restarts 8 cycles 5390 energy -2261276
PASS 9 n 0 steps 4 restarts 3 cycles 1 energy 0
PASS 10 n 3 steps 4 restarts 0 cycles 1 energy 0
PASS 11 n 256 steps 1 restarts 2 cycles 1932 energy -1373766
All tests passed, elapsed 172.2912256717682
Simulation exit 0
stderr:
[21 tool calls and 86 minutes left]
```

</details>

## Final answer

```python
    def elaborate(self, platform):
        m = Module()
        from amaranth import Const

        # Internal positions and momenta use 16 fractional bits. The pump
        # preserves all 30 fractional bits, with room for 65535 increments.
        XF = 16
        XW = 18
        YW = 54
        ONE = 1 << XF

        def delay(value, clocks, name, reset_less=True):
            for k in range(clocks):
                q = Signal(value.shape(), name=f"{name}_{k}",
                           reset_less=reset_less)
                m.d.sync += q.eq(value)
                value = q
            return value

        def multiply(a, b, name):
            # Registered <=18x18 products and a registered reduction tree:
            # no wide, unpipelined multiplier lies on a timing path.
            if len(a) < len(b):
                a, b = b, a
            assert len(b) <= 18
            width = len(a) + len(b)
            terms = []
            offset = 0
            while len(a) - offset > 18:
                limb = Cat(a[offset:offset + 17], Const(0, 1)).as_signed()
                p = Signal(signed(18 + len(b)), name=f"{name}_p{offset}",
                           reset_less=True)
                m.d.sync += p.eq(limb * b)
                terms.append((p, offset))
                offset += 17

            limb = a[offset:].as_signed()
            p = Signal(signed(len(limb) + len(b)),
                       name=f"{name}_p{offset}", reset_less=True)
            m.d.sync += p.eq(limb * b)
            terms.append((p, offset))

            level = []
            for p, offset in terms:
                q = Signal(signed(width), name=f"{name}_shift{offset}")
                m.d.comb += q.eq(p << offset)
                level.append(q)

            latency = 1
            while len(level) > 1:
                nxt = []
                for k in range(0, len(level), 2):
                    q = Signal(signed(width),
                               name=f"{name}_s{latency}_{k}",
                               reset_less=True)
                    if k + 1 < len(level):
                        m.d.sync += q.eq(level[k] + level[k + 1])
                    else:
                        m.d.sync += q.eq(level[k])
                    nxt.append(q)
                level = nxt
                latency += 1
            return level[0], latency

        active_n = Signal(9)
        steps = Signal(16)
        restarts = Signal(8)
        dt = Signal(signed(16))
        c0 = Signal(signed(16))
        delta = Signal(signed(16))
        a_step = Signal(signed(32))
        pump = Signal(signed(48))
        spring = Signal(signed(49))
        active_mask = Signal(N_SPINS)
        signs = Signal(N_SPINS)
        next_signs = Signal(N_SPINS)
        step_no = Signal(16)
        restart_no = Signal(8)
        have_best = Signal()

        scan_en = Signal()
        scan_row = Signal(8)
        scan_energy = Signal()
        m.d.comb += scan_en.eq(0)

        # Two adjacent columns per 32-bit bank. Granular writes preserve
        # the other column, including for isolated/out-of-order pushes.
        # These banks map to 128 DP16KD blocks and provide a full row/clock.
        j_reads = []
        for bank in range(N_SPINS // 2):
            mem = Memory(shape=32, depth=N_SPINS, init=[],
                         attrs={"ram_style": "block"})
            m.submodules[f"j_{bank}"] = mem
            wp = mem.write_port(granularity=16)
            rp = mem.read_port()

            select = (self.ld_en & ~self.ld_target &
                      (self.ld_index < J_COUNT) &
                      (self.ld_index[1:8] == bank))
            m.d.comb += [
                wp.addr.eq(self.ld_index[8:16]),
                wp.data.eq(Cat(self.ld_data, self.ld_data)),
                wp.en.eq(Cat(select & ~self.ld_index[0],
                             select & self.ld_index[0])),
                rp.addr.eq(scan_row),
                rp.en.eq(scan_en),
            ]
            j_reads.append(rp)

        hm = Memory(shape=signed(16), depth=H_COUNT, init=[],
                    attrs={"ram_style": "block"})
        xm = Memory(shape=signed(XW), depth=N_SPINS, init=[],
                    attrs={"ram_style": "block"})
        ym = Memory(shape=signed(YW), depth=N_SPINS, init=[],
                    attrs={"ram_style": "block"})
        m.submodules.h_memory = hm
        m.submodules.x_memory = xm
        m.submodules.y_memory = ym

        hw, hr = hm.write_port(), hm.read_port()
        xw, xr = xm.write_port(), xm.read_port()
        yw, yr = ym.write_port(), ym.read_port()

        m.d.comb += [
            hw.addr.eq(self.ld_index[:8]),
            hw.data.eq(self.ld_data),
            hw.en.eq(self.ld_en & self.ld_target &
                     (self.ld_index < H_COUNT)),
        ]

        # Matrix tag: row[7:0], last_row, energy_mode, valid.
        # The sign snapshot remains frozen until every spin has updated.
        tag_in = Cat(scan_row, scan_row == (active_n - 1),
                     scan_energy, scan_en)
        matrix_tag = delay(tag_in, 1, "j_read_tag", False)

        terms = []
        for j in range(N_SPINS):
            v = j_reads[j // 2].data[
                16 * (j % 2):16 * (j % 2 + 1)
            ].as_signed()
            t = Signal(signed(17), name=f"j_term_{j}", reset_less=True)
            m.d.sync += t.eq(
                Mux(active_mask[j], Mux(signs[j], v, -v), 0)
            )
            terms.append(t)
        matrix_tag = delay(matrix_tag, 1, "j_term_tag", False)

        width = 17
        level_no = 0
        while len(terms) > 1:
            width += 1
            reduced = []
            for j in range(0, len(terms), 2):
                t = Signal(signed(width),
                           name=f"j_sum_{level_no}_{j // 2}",
                           reset_less=True)
                m.d.sync += t.eq(terms[j] + terms[j + 1])
                reduced.append(t)
            terms = reduced
            matrix_tag = delay(
                matrix_tag, 1, f"j_sum_tag_{level_no}", False
            )
            level_no += 1

        # The final sum is signed 25-bit, including the +256*32768 case.
        row_sum = delay(terms[0], 1, "row_sum")
        row_tag = delay(matrix_tag, 1, "row_tag", False)
        for rp in (hr, xr, yr):
            m.d.comb += [
                rp.addr.eq(matrix_tag[:8]),
                rp.en.eq(matrix_tag[10]),
            ]

        # Register the field and state after synchronous memory reads.
        # Update tag: row[7:0], last_row, valid.
        field = Signal(signed(25), reset_less=True)
        x = Signal(signed(XW), reset_less=True)
        y = Signal(signed(YW), reset_less=True)
        tag = Signal(10)
        m.d.sync += [
            field.eq(row_sum + hr.data),
            x.eq(xr.data),
            y.eq(yr.data),
            tag.eq(Cat(row_tag[:9], row_tag[10] & ~row_tag[9])),
        ]

        cp, cl = multiply(field, c0, "coupling_scale")
        sp, sl = multiply(x, spring, "spring_force")
        latency = max(cl, sl)
        cp = delay(cp, latency - cl, "coupling_align")
        sp = delay(sp, latency - sl, "spring_align")
        x = delay(x, latency, "force_x")
        y = delay(y, latency, "force_y")
        tag = delay(tag, latency, "force_tag", False)

        force = Signal(signed(38), reset_less=True)
        m.d.sync += force.eq(
            (cp >> (FXP_FRAC + C0_FRAC - XF)) -
            (sp >> PUMP_FRAC)
        )
        x = delay(x, 1, "force_sub_x")
        y = delay(y, 1, "force_sub_y")
        tag = delay(tag, 1, "force_sub_tag", False)

        dy, latency = multiply(force, dt, "force_dt")
        x = delay(x, latency, "dy_x")
        y = delay(y, latency, "dy_y")
        tag = delay(tag, latency, "dy_tag", False)

        new_y = Signal(signed(YW), reset_less=True)
        m.d.sync += new_y.eq(y + (dy >> FXP_FRAC))
        x = delay(x, 1, "new_y_x")
        tag = delay(tag, 1, "new_y_tag", False)

        # Position uses the newly updated momentum.
        yd, latency = multiply(new_y, delta, "y_delta")
        x = delay(x, latency, "yd_x")
        y = delay(new_y, latency, "yd_y")
        tag = delay(tag, latency, "yd_tag", False)

        velocity = Signal(signed(YW + 16 - FXP_FRAC))
        m.d.comb += velocity.eq(yd >> FXP_FRAC)
        dx, latency = multiply(velocity, dt, "velocity_dt")
        x = delay(x, latency, "dx_x")
        y = delay(y, latency, "dx_y")
        tag = delay(tag, latency, "dx_tag", False)

        candidate = Signal(
            signed(YW + 2 * (16 - FXP_FRAC) + 1),
            reset_less=True
        )
        m.d.sync += candidate.eq(x + (dx >> FXP_FRAC))
        y = delay(y, 1, "wall_y")
        wb_tag = delay(tag, 1, "wall_tag", False)

        wall = (candidate > ONE) | (candidate < -ONE)
        clipped_x = Signal(signed(XW))
        m.d.comb += [
            clipped_x.eq(Mux(candidate > ONE, ONE,
                             Mux(candidate < -ONE, -ONE, candidate))),
            xw.en.eq(wb_tag[9]),
            xw.addr.eq(wb_tag[:8]),
            xw.data.eq(clipped_x),
            yw.en.eq(wb_tag[9]),
            yw.addr.eq(wb_tag[:8]),
            yw.data.eq(Mux(wall, 0, y)),
        ]
        with m.If(wb_tag[9]):
            m.d.sync += next_signs.bit_select(
                wb_tag[:8], 1
            ).eq(candidate >= 0)

        # For symmetric zero-diagonal J:
        # E = -1/2 sum_i s_i (sum_j J_ij s_j + 2*h_i).
        # Keep the doubled energy wide; report raw Q14 energy in word 12.
        e_field = Signal(signed(26), reset_less=True)
        e_sign = Signal(reset_less=True)
        e_tag = Signal(2)
        m.d.sync += [
            e_field.eq(row_sum + (hr.data << 1)),
            e_sign.eq(signs.bit_select(row_tag[:8], 1)),
            e_tag.eq(Cat(row_tag[8], row_tag[10] & row_tag[9])),
        ]

        e_term = Signal(signed(27), reset_less=True)
        m.d.sync += e_term.eq(Mux(e_sign, -e_field, e_field))
        e_tag = delay(e_tag, 1, "energy_tag", False)

        e_acc = Signal(signed(34))
        evaluated_energy = Signal(signed(32))
        with m.If(e_tag[1]):
            m.d.sync += e_acc.eq(e_acc + e_term)
            with m.If(e_tag[0]):
                m.d.sync += evaluated_energy.eq((e_acc + e_term) >> 1)

        # Rejection sampling is uniform over the representable Q16 values
        # in [-floor(0.1*2^16), +floor(0.1*2^16)].
        rng = Signal(32)
        r1, r2, r3 = Signal(32), Signal(32), Signal(32)
        m.d.comb += [
            r1.eq(rng ^ (rng << 13)),
            r2.eq(r1 ^ (r1 >> 17)),
            r3.eq(r2 ^ (r2 << 5)),
        ]

        init_row = Signal(8)
        rx, ry = r3[:14], r3[16:30]
        init_x = Signal(signed(XW))
        init_y = Signal(signed(XW))
        m.d.comb += [
            init_x.eq(Cat(rx, Const(0, 1)).as_signed() - 6553),
            init_y.eq(Cat(ry, Const(0, 1)).as_signed() - 6553),
        ]

        with m.If(self.busy):
            m.d.sync += self.cycles.eq(self.cycles + 1)

        with m.FSM(name="controller"):
            with m.State("IDLE"):
                with m.If(self.start):
                    m.d.sync += [
                        self.busy.eq(1),
                        self.done.eq(0),
                        self.cycles.eq(0),
                        self.spins.eq(0),
                        self.best_energy.eq(0),
                        have_best.eq(0),
                        active_n.eq(Mux(self.n_spins > N_SPINS,
                                        N_SPINS, self.n_spins)),
                        steps.eq(self.n_steps),
                        restarts.eq(self.n_restarts),
                        dt.eq(self.dt),
                        c0.eq(self.c0),
                        delta.eq(self.delta),
                        a_step.eq(self.a_step),
                        pump.eq(0),
                        step_no.eq(0),
                        restart_no.eq(0),
                        signs.eq(0),
                        next_signs.eq(0),
                        init_row.eq(0),
                        rng.eq(Mux(self.seed == 0, 0x6D2B79F5,
                                   self.seed)),
                    ]
                    for j in range(N_SPINS):
                        m.d.sync += active_mask[j].eq(j < self.n_spins)

                    with m.If((self.n_spins == 0) |
                              (self.n_restarts == 0)):
                        m.next = "EMPTY"
                    with m.Else():
                        m.next = "INIT"

            with m.State("EMPTY"):
                m.d.sync += [self.busy.eq(0), self.done.eq(1)]
                m.next = "IDLE"

            with m.State("INIT"):
                m.d.sync += rng.eq(r3)
                with m.If((rx < 13107) & (ry < 13107)):
                    m.d.comb += [
                        xw.en.eq(1),
                        xw.addr.eq(init_row),
                        xw.data.eq(init_x),
                        yw.en.eq(1),
                        yw.addr.eq(init_row),
                        yw.data.eq(init_y),
                    ]
                    m.d.sync += signs.bit_select(
                        init_row, 1
                    ).eq(init_x >= 0)

                    with m.If(init_row == active_n - 1):
                        with m.If(steps == 0):
                            m.next = "ENERGY_BEGIN"
                        with m.Else():
                            m.next = "STEP_BEGIN"
                    with m.Else():
                        m.d.sync += init_row.eq(init_row + 1)

            with m.State("STEP_BEGIN"):
                m.d.sync += [
                    scan_row.eq(0),
                    scan_energy.eq(0),
                    spring.eq(
                        (delta << (PUMP_FRAC - FXP_FRAC)) - pump
                    ),
                ]
                m.next = "SCAN"

            with m.State("ENERGY_BEGIN"):
                m.d.sync += [
                    scan_row.eq(0),
                    scan_energy.eq(1),
                    e_acc.eq(0),
                ]
                m.next = "SCAN"

            with m.State("SCAN"):
                m.d.comb += scan_en.eq(1)
                with m.If(scan_row == active_n - 1):
                    with m.If(scan_energy):
                        m.next = "ENERGY_DRAIN"
                    with m.Else():
                        m.next = "STEP_DRAIN"
                with m.Else():
                    m.d.sync += scan_row.eq(scan_row + 1)

            with m.State("STEP_DRAIN"):
                with m.If(wb_tag[9] & wb_tag[8]):
                    m.next = "STEP_END"

            with m.State("STEP_END"):
                # The final sign write completed on the preceding edge.
                m.d.sync += [
                    signs.eq(next_signs),
                    pump.eq(pump + a_step),
                    step_no.eq(step_no + 1),
                ]
                with m.If(step_no + 1 >= steps):
                    m.next = "ENERGY_BEGIN"
                with m.Else():
                    m.next = "STEP_BEGIN"

            with m.State("ENERGY_DRAIN"):
                with m.If(e_tag[1] & e_tag[0]):
                    m.next = "CHECK"

            with m.State("CHECK"):
                with m.If(~have_best |
                          (evaluated_energy < self.best_energy)):
                    m.d.sync += [
                        self.best_energy.eq(evaluated_energy),
                        self.spins.eq(signs & active_mask),
                        have_best.eq(1),
                    ]

                with m.If(restart_no + 1 >= restarts):
                    m.d.sync += [self.done.eq(1), self.busy.eq(0)]
                    m.next = "IDLE"
                with m.Else():
                    # Continue the PRNG stream rather than repeating a seed.
                    m.d.sync += [
                        restart_no.eq(restart_no + 1),
                        init_row.eq(0),
                        step_no.eq(0),
                        pump.eq(0),
                        signs.eq(0),
                        next_signs.eq(0),
                    ]
                    m.next = "INIT"

        return m
```
