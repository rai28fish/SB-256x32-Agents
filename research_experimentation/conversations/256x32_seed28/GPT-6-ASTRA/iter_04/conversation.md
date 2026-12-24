# GPT-6-ASTRA, seed 28, iteration 4

**Status:** answered · **Tool calls:** 5 of 30 · **Tool time:** 16 of 90 min · **Output tokens:** 33,571 · [Jump to the final answer](#final-answer)

## Message sent to the model

<details>
<summary>Message (64 lines, click to open)</summary>

```text
Implement the feedback below to improve your elaborate function:

*Validation feedback* (minimum standards for the solver):

  elaboration:
    [pass] elaborates to Verilog -- 65346 lines

  simulation:
    [pass] build id reports 256 spins -- got 256
    [pass] busy asserted after start
    [pass] terminated within cycle cap
    [pass] done asserted
    [pass] busy cleared at end
    [pass] cycles counter nonzero -- 9,499

*Synthesis feedback* (yosys):

resource                 used    limit       %
----------------------------------------------
LUT4                   15,402   83,000   18.6%
FF                     24,161   83,000   29.1%
BRAM (DP16KD)             112      208   53.8%
DSP (MULT18X18D)           80      156   51.3%
logic est. (w/ carry)   26,608   83,000   32.1%

*Place and route feedback* (nextpnr-ecp5):

Build failed.
  placement:  no placement times in this log
  timing:     not reported (place-and-route did not
  reach timing analysis)
  routing:    not reached

  post-pnr utilisation:
    TRELLIS_IO              15 /     365  4%
    DCCA                     3 /      56  5%
    DP16KD                 122 /     208  58%
    MULT18X18D              80 /     156  51%
    EHXPLLL                  1 /       4  25%
    IOLOGIC                  6 /     224  2%
    TRELLIS_FF          28,606 /  83,640  34%
    TRELLIS_COMB        35,456 /  83,640  42%
    TRELLIS_RAMW           168 /  10,455  1%

  errors:
    ERROR: Unable to find legal placement for cell
  'user_design.core._00086__LUT4_Z_2' of type
  'TRELLIS_COMB' after 10001 attempts, check
  constraints and utilisation. Use
  `--placer-heap-cell-placement-timeout` to change
  the number of attempts.

    yosys             5m18.4s   ok
    nextpnr-ecp5      0m12.6s   FAILED
    whole build       5m56.8s                                      

*FPGA feedback*:

None (build did not complete)


All rules and requirements from the first message still apply, including the
output format. You have a new, empty sandbox with the same shell/bash tool and
the same limits. This concludes the feedback for attempt 3 of 5.
```

</details>

### Tool call 1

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
        self.start=Signal(); self.n_spins=Signal(range(N_SPINS+1))
        self.n_steps=Signal(16); self.n_restarts=Signal(8); self.seed=Signal(32)
        self.dt=Signal(signed(16)); self.c0=Signal(signed(16)); self.delta=Signal(signed(16)); self.a_step=Signal(signed(32))
        self.ld_target=Signal(); self.ld_index=Signal(17); self.ld_data=Signal(signed(16)); self.ld_en=Signal()
        self.done=Signal(); self.busy=Signal(); self.spins=Signal(N_SPINS); self.best_energy=Signal(signed(32)); self.cycles=Signal(32)

    def elaborate(self, platform):
        m = Module()
        from amaranth import Const

        LANES, LB = 4, 2
        XF, XW, YW, FW = 16, 18, 52, 38
        ONE = 1 << XF

        def delay(v, clocks, name, reset_less=True):
            for k in range(clocks):
                q = Signal(v.shape(), name=f"{name}_{k}", reset_less=reset_less)
                m.d.sync += q.eq(v)
                v = q
            return v

        def add_word(a, b, width, name, subtract=False):
            # Exact modular addition/subtraction, but with short physical
            # carry chains. Carry between 16-bit chunks uses lookahead logic.
            # No extra arithmetic rounding or pipeline stage is introduced.
            aa = Signal(signed(width), name=name + "_a")
            bb = Signal(signed(width), name=name + "_b")
            out = Signal(signed(width), name=name + "_out")
            m.d.comb += [aa.eq(a), bb.eq(b)]
            if width <= 24:
                m.d.comb += out.eq(aa - bb if subtract else aa + bb)
            else:
                bv = ~bb if subtract else bb
                carry = Const(1 if subtract else 0, 1)
                for lo in range(0, width, 16):
                    hi = min(lo + 16, width)
                    bits = hi - lo
                    part = Signal(bits + 1, name=f"{name}_part{lo}")
                    nxt = Signal(name=f"{name}_carry{hi}")
                    m.d.comb += [
                        part.eq(aa[lo:hi] + bv[lo:hi]),
                        out[lo:hi].eq(part[:bits] + carry),
                        nxt.eq(part[bits] | (part[:bits].all() & carry)),
                    ]
                    carry = nxt
            return out

        def multiply(a, b, name):
            # Registered <=18x18 partial products and a registered tree.
            if len(a) < len(b):
                a, b = b, a
            assert len(b) <= 18
            width = len(a) + len(b)
            parts = []
            offset = 0
            while len(a) - offset > 18:
                limb = Cat(a[offset:offset + 17], Const(0, 1)).as_signed()
                p = Signal(signed(18 + len(b)), name=f"{name}_p{offset}", reset_less=True)
                m.d.sync += p.eq(limb * b)
                parts.append((p, offset))
                offset += 17
            limb = a[offset:].as_signed()
            p = Signal(signed(len(limb) + len(b)), name=f"{name}_p{offset}", reset_less=True)
            m.d.sync += p.eq(limb * b)
            parts.append((p, offset))
            level = []
            for p, shift in parts:
                q = Signal(signed(width), name=f"{name}_shift{shift}")
                m.d.comb += q.eq(p << shift)
                level.append(q)
            latency = 1
            while len(level) > 1:
                nxt = []
                for k in range(0, len(level), 2):
                    q = Signal(signed(width), name=f"{name}_s{latency}_{k}", reset_less=True)
                    if k + 1 < len(level):
                        m.d.sync += q.eq(add_word(level[k], level[k + 1], width,
                                                f"{name}_add{latency}_{k}"))
                    else:
                        m.d.sync += q.eq(level[k])
                    nxt.append(q)
                level = nxt
                latency += 1
            return level[0], latency

        def reduce_tree(terms, tag, name, four_way=False):
            level = 0
            while len(terms) > 1:
                nxt = []
                stride = 4 if four_way else 2
                for k in range(0, len(terms), stride):
                    width = len(terms[k]) + (2 if four_way else 1)
                    q = Signal(signed(width), name=f"{name}_{level}_{k}", reset_less=True)
                    if four_way:
                        m.d.sync += q.eq((terms[k] + terms[k + 1]) +
                                         (terms[k + 2] + terms[k + 3]))
                    else:
                        m.d.sync += q.eq(add_word(terms[k], terms[k + 1], width,
                                                f"{name}_add{level}_{k}"))
                    nxt.append(q)
                terms = nxt
                tag = delay(tag, 1, f"{name}_tag{level}", False)
                level += 1
            return terms[0], tag

        active_n = Signal(9)
        steps, restarts = Signal(16), Signal(8)
        dt, c0, delta = (Signal(signed(16)) for _ in range(3))
        a_step = Signal(signed(32))
        pump, spring = Signal(signed(48)), Signal(signed(49))
        pump_next = add_word(pump, a_step, 48, "pump_next")
        spring_next = add_word(delta << (PUMP_FRAC - FXP_FRAC), pump, 49,
                               "spring_next", True)
        active_mask, signs = Signal(N_SPINS), Signal(N_SPINS)
        next_signs = [Signal(N_SPINS // LANES, name=f"next_signs_{k}") for k in range(LANES)]
        step_no, restart_no = Signal(16), Signal(8)
        have_best = Signal()
        use_fast = Signal()
        common = Signal(signed(16))
        scan_row = Signal(8)
        scan_half = Signal()
        scan_energy = Signal()
        fast_en, slow_en = Signal(), Signal()
        m.d.comb += [fast_en.eq(0), slow_en.eq(0)]

        # Preserve every J entry in 64 full-depth BRAM banks.
        j_write = self.ld_en & ~self.ld_target & (self.ld_index < J_COUNT)
        jr = []
        for bank in range(64):
            mem = Memory(shape=32, depth=512, init=[], attrs={"ram_style": "block"})
            m.submodules[f"j_{bank}"] = mem
            wp, rp = mem.write_port(granularity=16), mem.read_port()
            selected = j_write & (self.ld_index[1:7] == bank)
            m.d.comb += [wp.addr.eq(self.ld_index[7:16]),
                         wp.data.eq(Cat(self.ld_data, self.ld_data)),
                         wp.en.eq(Cat(selected & ~self.ld_index[0], selected & self.ld_index[0])),
                         rp.addr.eq(Cat(scan_half, scan_row)), rp.en.eq(slow_en)]
            jr.append(rp)

        # Certify an optional exact common-weight cache. A partial, indexed,
        # or nonuniform load always falls back to the full matrix above.
        cache_valid = Signal()
        loading, load_good, uniform, saw_nonzero = (Signal() for _ in range(4))
        expected_index = Signal(17)
        loaded_common = Signal(signed(16))
        row_bits = Signal(N_SPINS, reset_less=True)
        pushed_bits = Cat(row_bits[1:], self.ld_data != 0)
        with m.If(j_write):
            m.d.sync += [row_bits.eq(pushed_bits), cache_valid.eq(0)]
            with m.If(self.ld_index == 0):
                m.d.sync += [loading.eq(1), load_good.eq(1), uniform.eq(1), expected_index.eq(1),
                             loaded_common.eq(self.ld_data), saw_nonzero.eq(self.ld_data != 0)]
            with m.Else():
                m.d.sync += expected_index.eq(self.ld_index + 1)
                with m.If(~loading | (self.ld_index != expected_index)):
                    m.d.sync += load_good.eq(0)
                with m.If(self.ld_data != 0):
                    with m.If(~saw_nonzero):
                        m.d.sync += [loaded_common.eq(self.ld_data), saw_nonzero.eq(1)]
                    with m.Elif(self.ld_data != loaded_common):
                        m.d.sync += uniform.eq(0)
                with m.If(self.ld_index == J_COUNT - 1):
                    m.d.sync += [cache_valid.eq(loading & load_good & uniform &
                                               (self.ld_index == expected_index) &
                                               ((self.ld_data == 0) | ~saw_nonzero |
                                                (self.ld_data == loaded_common))), loading.eq(0)]

        cache_reads = []
        h_reads, x_reads, y_reads = [], [], []
        x_writes, y_writes = [], []
        for lane in range(LANES):
            cm = Memory(shape=N_SPINS, depth=N_SPINS // LANES, init=[], attrs={"ram_style": "block"})
            hm = Memory(shape=signed(16), depth=N_SPINS // LANES, init=[], attrs={"ram_style": "block"})
            xm = Memory(shape=signed(XW), depth=N_SPINS // LANES, init=[], attrs={"ram_style": "block"})
            ym = Memory(shape=signed(YW), depth=N_SPINS // LANES, init=[], attrs={"ram_style": "block"})
            m.submodules[f"mask_{lane}"] = cm
            m.submodules[f"h_{lane}"] = hm
            m.submodules[f"x_{lane}"] = xm
            m.submodules[f"y_{lane}"] = ym
            cw, cr = cm.write_port(), cm.read_port()
            hw, hr = hm.write_port(), hm.read_port()
            xw, xr = xm.write_port(), xm.read_port()
            yw, yr = ym.write_port(), ym.read_port()
            m.d.comb += [cw.en.eq(j_write & (self.ld_index[:8] == 255) &
                                 (self.ld_index[8:8 + LB] == lane)),
                         cw.addr.eq(self.ld_index[8 + LB:16]), cw.data.eq(pushed_bits),
                         cr.addr.eq(scan_row[LB:]), cr.en.eq(fast_en),
                         hw.en.eq(self.ld_en & self.ld_target & (self.ld_index < H_COUNT) &
                                  (self.ld_index[:LB] == lane)),
                         hw.addr.eq(self.ld_index[LB:8]), hw.data.eq(self.ld_data)]
            cache_reads.append(cr)
            h_reads.append(hr); x_reads.append(xr); y_reads.append(yr)
            x_writes.append(xw); y_writes.append(yw)

        # Generic path: 128 signed coefficients/clock, two clocks/row.
        # Slow tag: row[7:0], final_row, energy, half, valid.
        slow_tag = delay(Cat(scan_row, scan_row == active_n - 1, scan_energy,
                             scan_half, slow_en), 1, "slow_read", False)
        slow_signs = signs.word_select(slow_tag[10], 128)
        slow_active = active_mask.word_select(slow_tag[10], 128)
        terms = []
        for j in range(128):
            v = jr[j // 2].data[16 * (j % 2):16 * (j % 2 + 1)].as_signed()
            q = Signal(signed(17), name=f"slow_term_{j}", reset_less=True)
            m.d.sync += q.eq(Mux(slow_active[j], Mux(slow_signs[j], v, -v), 0))
            terms.append(q)
        slow_tag = delay(slow_tag, 1, "slow_terms", False)
        slow_sum, slow_tag = reduce_tree(terms, slow_tag, "slow_sum")
        first_half = Signal(signed(24), reset_less=True)
        with m.If(slow_tag[11] & ~slow_tag[10]):
            m.d.sync += first_half.eq(slow_sum)
        full_sum = add_word(first_half, slow_sum, 25, "full_row_sum")

        wb_last_flags, energy_last_flags, energy_accs = [], [], []
        for lane in range(LANES):
            prefix = f"lane{lane}"
            row_index = Cat(Const(lane, LB), scan_row[LB:])
            # Fast tag: row[7:0], final_row, energy, valid.
            fast_tag = delay(Cat(row_index, row_index == active_n - 1, scan_energy,
                                 fast_en & (row_index < active_n)), 1, prefix + "_read", False)
            terms = []
            for j in range(N_SPINS):
                q = Signal(signed(2), name=f"{prefix}_term{j}", reset_less=True)
                m.d.sync += q.eq(Mux(cache_reads[lane].data[j] & active_mask[j],
                                     Mux(signs[j], 1, -1), 0))
                terms.append(q)
            fast_tag = delay(fast_tag, 1, prefix + "_terms", False)
            signed_count, fast_tag = reduce_tree(terms, fast_tag, prefix + "_count", True)
            request_tag = Signal(11)
            m.d.comb += request_tag.eq(Mux(use_fast, fast_tag,
                Cat(slow_tag[:10], slow_tag[11] & slow_tag[10] & (slow_tag[:LB] == lane))))
            for rp in (h_reads[lane], x_reads[lane], y_reads[lane]):
                m.d.comb += [rp.en.eq(request_tag[10]), rp.addr.eq(request_tag[LB:8])]
            row_tag = delay(request_tag, 1, prefix + "_row_tag", False)
            row_sum = Signal(signed(25), name=prefix + "_row_sum", reset_less=True)
            m.d.sync += row_sum.eq(Mux(use_fast, signed_count * common, full_sum))

            field = Signal(signed(25), name=prefix + "_field", reset_less=True)
            x = Signal(signed(XW), name=prefix + "_x", reset_less=True)
            y = Signal(signed(YW), name=prefix + "_y", reset_less=True)
            tag = Signal(10, name=prefix + "_tag")
            m.d.sync += [field.eq(add_word(row_sum, h_reads[lane].data, 25, prefix + "_field_add")),
                         x.eq(x_reads[lane].data), y.eq(y_reads[lane].data),
                         tag.eq(Cat(row_tag[:9], row_tag[10] & ~row_tag[9]))]
            cp, cl = multiply(field, c0, prefix + "_coupling")
            sp, sl = multiply(x, spring, prefix + "_spring")
            latency = max(cl, sl)
            cp = delay(cp, latency - cl, prefix + "_cp_align")
            sp = delay(sp, latency - sl, prefix + "_sp_align")
            x = delay(x, latency, prefix + "_force_x")
            y = delay(y, latency, prefix + "_force_y")
            tag = delay(tag, latency, prefix + "_force_tag", False)
            force = Signal(signed(FW), name=prefix + "_force", reset_less=True)
            m.d.sync += force.eq(add_word(cp >> (FXP_FRAC + C0_FRAC - XF), sp >> PUMP_FRAC,
                                         FW, prefix + "_force_sub", True))
            x = delay(x, 1, prefix + "_sub_x")
            y = delay(y, 1, prefix + "_sub_y")
            tag = delay(tag, 1, prefix + "_sub_tag", False)
            dy, latency = multiply(force, dt, prefix + "_force_dt")
            x = delay(x, latency, prefix + "_dy_x")
            y = delay(y, latency, prefix + "_dy_y")
            tag = delay(tag, latency, prefix + "_dy_tag", False)
            new_y = Signal(signed(YW), name=prefix + "_new_y", reset_less=True)
            m.d.sync += new_y.eq(add_word(y, dy >> FXP_FRAC, YW, prefix + "_momentum_add"))
            x = delay(x, 1, prefix + "_new_y_x")
            tag = delay(tag, 1, prefix + "_new_y_tag", False)
            yd, latency = multiply(new_y, delta, prefix + "_y_delta")
            x = delay(x, latency, prefix + "_yd_x")
            y = delay(new_y, latency, prefix + "_yd_y")
            tag = delay(tag, latency, prefix + "_yd_tag", False)
            velocity = Signal(signed(YW + 16 - FXP_FRAC), name=prefix + "_velocity")
            m.d.comb += velocity.eq(yd >> FXP_FRAC)
            dx, latency = multiply(velocity, dt, prefix + "_velocity_dt")
            x = delay(x, latency, prefix + "_dx_x")
            y = delay(y, latency, prefix + "_dx_y")
            tag = delay(tag, latency, prefix + "_dx_tag", False)
            CW = YW + 2 * (16 - FXP_FRAC) + 1
            candidate = Signal(signed(CW), name=prefix + "_candidate", reset_less=True)
            m.d.sync += candidate.eq(add_word(x, dx >> FXP_FRAC, CW, prefix + "_position_add"))
            y = delay(y, 1, prefix + "_wall_y")
            tag = delay(tag, 1, prefix + "_wall_tag", False)
            wall = (candidate > ONE) | (candidate < -ONE)
            m.d.comb += [x_writes[lane].en.eq(tag[9]), x_writes[lane].addr.eq(tag[LB:8]),
                         x_writes[lane].data.eq(Mux(candidate > ONE, ONE,
                                                  Mux(candidate < -ONE, -ONE, candidate))),
                         y_writes[lane].en.eq(tag[9]), y_writes[lane].addr.eq(tag[LB:8]),
                         y_writes[lane].data.eq(Mux(wall, 0, y))]
            with m.If(tag[9]):
                m.d.sync += next_signs[lane].bit_select(tag[LB:8], 1).eq(candidate >= 0)
            wb_last_flags.append(tag[9] & tag[8])

            ef = Signal(signed(26), name=prefix + "_ef", reset_less=True)
            es = Signal(name=prefix + "_es", reset_less=True)
            et = Signal(2, name=prefix + "_et")
            m.d.sync += [ef.eq(add_word(row_sum, h_reads[lane].data << 1, 26, prefix + "_energy_field")),
                         es.eq(signs.bit_select(row_tag[:8], 1)),
                         et.eq(Cat(row_tag[8], row_tag[10] & row_tag[9]))]
            term = Signal(signed(27), name=prefix + "_energy_term", reset_less=True)
            m.d.sync += term.eq(Mux(es, -ef, ef))
            et = delay(et, 1, prefix + "_energy_tag", False)
            acc = Signal(signed(34), name=prefix + "_energy_acc")
            esum = add_word(acc, term, 34, prefix + "_energy_add")
            with m.If(et[1]):
                m.d.sync += acc.eq(esum)
            energy_accs.append(acc)
            energy_last_flags.append(et[1] & et[0])

        energy_total, _ = reduce_tree(energy_accs, Const(0, 1), "energy_total")
        evaluated_energy = Signal(signed(32))
        m.d.comb += evaluated_energy.eq(energy_total >> 1)
        energy_wait = Signal(range(LB + 1))
        all_next_signs = Cat(next_signs[j % LANES][j // LANES] for j in range(N_SPINS))

        rng = Signal(32)
        r1, r2, r3 = Signal(32), Signal(32), Signal(32)
        m.d.comb += [r1.eq(rng ^ (rng << 13)), r2.eq(r1 ^ (r1 >> 17)), r3.eq(r2 ^ (r2 << 5))]
        rx, ry = r3[:14], r3[16:30]
        ix, iy = Signal(signed(XW)), Signal(signed(XW))
        m.d.comb += [ix.eq(Cat(rx, Const(0, 1)).as_signed() - 6553),
                     iy.eq(Cat(ry, Const(0, 1)).as_signed() - 6553)]
        init_row = Signal(8)
        with m.If(self.busy):
            m.d.sync += self.cycles.eq(self.cycles + 1)

        with m.FSM(name="controller"):
            with m.State("IDLE"):
                with m.If(self.start):
                    m.d.sync += [self.busy.eq(1), self.done.eq(0), self.cycles.eq(0), self.spins.eq(0),
                                 self.best_energy.eq(0), have_best.eq(0),
                                 active_n.eq(Mux(self.n_spins > N_SPINS, N_SPINS, self.n_spins)),
                                 steps.eq(self.n_steps), restarts.eq(self.n_restarts),
                                 dt.eq(self.dt), c0.eq(self.c0), delta.eq(self.delta), a_step.eq(self.a_step),
                                 pump.eq(0), step_no.eq(0), restart_no.eq(0), signs.eq(0), init_row.eq(0),
                                 rng.eq(Mux(self.seed == 0, 0x6D2B79F5, self.seed)),
                                 use_fast.eq(cache_valid & ~j_write), common.eq(loaded_common)]
                    for v in next_signs:
                        m.d.sync += v.eq(0)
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
                    for lane in range(LANES):
                        with m.If(init_row[:LB] == lane):
                            m.d.comb += [x_writes[lane].en.eq(1), x_writes[lane].addr.eq(init_row[LB:]),
                                         x_writes[lane].data.eq(ix), y_writes[lane].en.eq(1),
                                         y_writes[lane].addr.eq(init_row[LB:]), y_writes[lane].data.eq(iy)]
                    m.d.sync += signs.bit_select(init_row, 1).eq(ix >= 0)
                    with m.If(init_row == active_n - 1):
                        with m.If(steps == 0):
                            m.next = "ENERGY_BEGIN"
                        with m.Else():
                            m.next = "STEP_BEGIN"
                    with m.Else():
                        m.d.sync += init_row.eq(init_row + 1)
            with m.State("STEP_BEGIN"):
                m.d.sync += [scan_row.eq(0), scan_half.eq(0), scan_energy.eq(0), spring.eq(spring_next)]
                m.next = "SCAN"
            with m.State("ENERGY_BEGIN"):
                m.d.sync += [scan_row.eq(0), scan_half.eq(0), scan_energy.eq(1)]
                for acc in energy_accs:
                    m.d.sync += acc.eq(0)
                m.next = "SCAN"
            with m.State("SCAN"):
                complete = Signal()
                m.d.comb += complete.eq(0)
                with m.If(use_fast):
                    m.d.comb += fast_en.eq(1)
                    with m.If(scan_row + LANES >= active_n):
                        m.d.comb += complete.eq(1)
                    with m.Else():
                        m.d.sync += scan_row.eq(scan_row + LANES)
                with m.Else():
                    m.d.comb += slow_en.eq(1)
                    m.d.sync += scan_half.eq(~scan_half)
                    with m.If(scan_half):
                        with m.If(scan_row == active_n - 1):
                            m.d.comb += complete.eq(1)
                        with m.Else():
                            m.d.sync += scan_row.eq(scan_row + 1)
                with m.If(complete):
                    with m.If(scan_energy):
                        m.next = "ENERGY_DRAIN"
                    with m.Else():
                        m.next = "STEP_DRAIN"
            with m.State("STEP_DRAIN"):
                with m.If(Cat(wb_last_flags).any()):
                    m.next = "STEP_END"
            with m.State("STEP_END"):
                m.d.sync += [signs.eq(all_next_signs), pump.eq(pump_next), step_no.eq(step_no + 1)]
                with m.If(step_no + 1 >= steps):
                    m.next = "ENERGY_BEGIN"
                with m.Else():
                    m.next = "STEP_BEGIN"
            with m.State("ENERGY_DRAIN"):
                with m.If(Cat(energy_last_flags).any()):
                    m.d.sync += energy_wait.eq(LB - 1)
                    m.next = "ENERGY_SUM"
            with m.State("ENERGY_SUM"):
                with m.If(energy_wait == 0):
                    m.next = "CHECK"
                with m.Else():
                    m.d.sync += energy_wait.eq(energy_wait - 1)
            with m.State("CHECK"):
                with m.If(~have_best | (evaluated_energy < self.best_energy)):
                    m.d.sync += [self.best_energy.eq(evaluated_energy), self.spins.eq(signs & active_mask), have_best.eq(1)]
                with m.If(restart_no + 1 >= restarts):
                    m.d.sync += [self.done.eq(1), self.busy.eq(0)]
                    m.next = "IDLE"
                with m.Else():
                    m.d.sync += [restart_no.eq(restart_no + 1), init_row.eq(0), step_no.eq(0), pump.eq(0), signs.eq(0)]
                    for v in next_signs:
                        m.d.sync += v.eq(0)
                    m.next = "INIT"
        return m

if __name__ == '__main__':
    from amaranth.back import rtlil
    import time
    c=SBCore();t=time.time()
    open('core.il','w').write(rtlil.convert(c,ports=[getattr(c,n) for n in 'start n_spins n_steps n_restarts seed dt c0 delta a_step ld_target ld_index ld_data ld_en done busy spins best_energy cycles'.split()]))
    print('RTLIL seconds',time.time()-t)
PY
python3 core.py
python3 - <<'PY'
import subprocess,time,json,collections
t=time.time()
with open('synth.log','w') as f:
 r=subprocess.run(['yosys','-Q','-T','-p','read_rtlil core.il; synth_ecp5 -top top -json core.json; stat'],stdout=f,stderr=subprocess.STDOUT)
print('Exit',r.returncode,'seconds',time.time()-t)
print(open('synth.log').read()[-1150:])
cells=json.load(open('core.json'))['modules']['top']['cells']
cc={n:c for n,c in cells.items() if c['type']=='CCU2C'}
cout={tuple(c['connections']['COUT']):n for n,c in cc.items()}
nextc={}
for n,c in cc.items():
 p=cout.get(tuple(c['connections']['CIN']))
 if p:nextc[p]=n
chains=[]
for n,c in cc.items():
 if tuple(c['connections']['CIN']) not in cout:
  root=n;count=1
  while n in nextc:n=nextc[n];count+=1
  chains.append((count,root))
print('Carry chain lengths (CCU2C cells):',collections.Counter(k for k,n in chains))
print('Longest:',sorted(chains,reverse=True)[:8])
PY
```

<details>
<summary>Output (57 lines, click to open)</summary>

```text
[exit code 0]
RTLIL seconds 3.6776866912841797
Exit 0 seconds 39.29981803894043
submodules
     4987   CCU2C
       53   L6MUX21
    15299   LUT4
      741   PFUMX
    21110   TRELLIS_FF

=== design hierarchy ===

        +----------Count including submodules.
        | 
      176 top

        +----------Count including submodules.
        | 
    35304 wires
    78642 wire bits
    35304 public wires
    78642 public wire bits
       20 ports
      505 port bits
        - memories
        - memory bits
        - processes
      176 cells
      112   DP16KD
       64   MULT18X18D
    42190 submodules
     4987   CCU2C
       53   L6MUX21
    15299   LUT4
      741   PFUMX
    21110   TRELLIS_FF

2.52. Executing CHECK pass (checking for obvious problems).
Checking module top...
Found and reported 0 problems.

2.53. Executing JSON backend.

3. Printing statistics.

=== top ===

        +----------Local Count, excluding submodules.
        | 
    35304 wires
    78642 wire bits
    35304 public wires
  
... [2,196 characters cut] ...
_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT'), (20, 'x_0.0.0_DIA16_TRELLIS_FF_Q_DI_LUT4_Z_B_LUT4_C_Z_LUT4_Z_D_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT'), (20, 'x_0.0.0_DIA16_TRELLIS_FF_Q_DI_LUT4_Z_B_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT')]
stderr:
[29 tool calls and 89 minutes left]
```

</details>

### Tool call 2

```bash
cat > chains.py <<'PY'
import json,collections
cells=json.load(open('core.json'))['modules']['top']['cells']
cc={n:c for n,c in cells.items() if c['type']=='CCU2C'}
cout={tuple(c['connections']['COUT']):n for n,c in cc.items()}
nextc={}
for n,c in cc.items():
 p=cout.get(tuple(c['connections']['CIN']))
 if p:nextc[p]=n
chains=[]
for n,c in cc.items():
 if tuple(c['connections']['CIN']) not in cout:
  root=n;count=1
  while n in nextc:n=nextc[n];count+=1
  chains.append((count,root))
print('Histogram:',sorted(collections.Counter(k for k,n in chains).items()))
print('Longest:',[(k,n[:110]) for k,n in sorted(chains,reverse=True)[:25]])
PY
python3 chains.py
```

Output:

```text
[exit code 0]
Histogram: [(1, 4), (2, 21), (3, 105), (4, 90), (5, 23), (7, 6), (8, 239), (9, 145), (10, 48), (11, 12), (12, 3), (13, 4), (16, 2), (20, 8)]
Longest: [(20, 'y_3.0.0_DIB9_TRELLIS_FF_Q_DI_LUT4_Z_D_LUT4_Z_B_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU'), (20, 'x_3.0.0_DIA16_TRELLIS_FF_Q_DI_LUT4_Z_B_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_'), (20, 'x_2.0.0_DIA16_TRELLIS_FF_Q_DI_LUT4_Z_B_LUT4_D_Z_LUT4_D_Z_LUT4_D_B_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN'), (20, 'x_2.0.0_DIA16_TRELLIS_FF_Q_DI_LUT4_Z_B_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_'), (20, 'x_1.0.0_DIA16_TRELLIS_FF_Q_DI_LUT4_Z_B_LUT4_C_Z_LUT4_D_B_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_CO'), (20, 'x_1.0.0_DIA16_TRELLIS_FF_Q_DI_LUT4_Z_B_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_'), (20, 'x_0.0.0_DIA16_TRELLIS_FF_Q_DI_LUT4_Z_B_LUT4_C_Z_LUT4_Z_D_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_CO'), (20, 'x_0.0.0_DIA16_TRELLIS_FF_Q_DI_LUT4_Z_B_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_'), (16, 'start_LUT4_C_1_Z_LUT4_Z_1_C_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_COUT_CIN_CCU2C_C'), (16, 'cycles_TRELLIS_FF_Q_5_DI_LUT4_Z_C_CCU2C_S1_CIN_CCU2C_COUT'), (13, 'lane3_energy_term_TRELLIS_FF_Q_4_DI_LUT4_Z_D_CCU2C_S1_CIN_CCU2C_COUT'), (13, 'lane2_energy_term_TRELLIS_FF_Q_4_DI_LUT4_Z_D_CCU2C_S1_CIN_CCU2C_COUT'), (13, 'lane1_energy_term_TRELLIS_FF_Q_4_DI_LUT4_Z_D_CCU2C_S1_CIN_CCU2C_COUT'), (13, 'lane0_energy_term_TRELLIS_FF_Q_4_DI_LUT4_Z_D_CCU2C_S1_CIN_CCU2C_COUT'), (12, 'slow_sum_6_0_TRELLIS_FF_Q_2_DI_CCU2C_S1'), (12, 'slow_sum_5_2_TRELLIS_FF_Q_2_DI_CCU2C_S1'), (12, 'slow_sum_5_0_TRELLIS_FF_Q_2_DI_CCU2C_S1'), (11, 'slow_sum_4_6_TRELLIS_FF_Q_1_DI_CCU2C_S0'), (11, 'slow_sum_4_4_TRELLIS_FF_Q_2_DI_CCU2C_S1'), (11, 'slow_sum_4_2_TRELLIS_FF_Q_2_DI_CCU2C_S1'), (11, 'slow_sum_4_0_TRELLIS_FF_Q_2_DI_CCU2C_S1'), (11, 'slow_sum_3_8_TRELLIS_FF_Q_2_DI_CCU2C_S1'), (11, 'slow_sum_3_6_TRELLIS_FF_Q_2_DI_CCU2C_S1'), (11, 'slow_sum_3_4_TRELLIS_FF_Q_1_DI_CCU2C_S0'), (11, 'slow_sum_3_2_TRELLIS_FF_Q_1_DI_CCU2C_S0')]
stderr:
[28 tool calls and 89 minutes left]
```

### Tool call 3

```bash
cp core.py core_before_clamp.py
python3 - <<'PY'
p='core.py';s=open(p).read()
s=s.replace('''            wall = (candidate > ONE) | (candidate < -ONE)
''','''            # Compare against +/-1 using bit reductions rather than long
            # carry-chain comparators on the wide position candidate.
            above = (~candidate[-1] &
                     (candidate[XF + 1:-1].any() |
                      (candidate[XF] & candidate[:XF].any())))
            below = candidate[-1] & ~candidate[XF:-1].all()
            wall = above | below
''')
s=s.replace('''x_writes[lane].data.eq(Mux(candidate > ONE, ONE,
                                                  Mux(candidate < -ONE, -ONE, candidate)))''','''x_writes[lane].data.eq(Mux(above, ONE, Mux(below, -ONE, candidate)))''')
s=s.replace('''m.d.sync += term.eq(Mux(es, -ef, ef))''','''neg_ef = add_word(Const(0, 1), ef, 27, prefix + "_energy_neg", True)
            m.d.sync += term.eq(Mux(es, neg_ef, ef))''')
s=s.replace('''        energy_wait = Signal(range(LB + 1))''','''        energy_difference = add_word(evaluated_energy, self.best_energy, 33,
                                     "best_comparison", True)
        energy_wait = Signal(range(LB + 1))''')
s=s.replace('''        with m.If(self.busy):
            m.d.sync += self.cycles.eq(self.cycles + 1)''','''        cycles_next = add_word(self.cycles, Const(1, 32), 32, "cycles_next")
        with m.If(self.busy):
            m.d.sync += self.cycles.eq(cycles_next)''')
s=s.replace('''with m.If(~have_best | (evaluated_energy < self.best_energy)):''','''with m.If(~have_best | energy_difference[-1]):''')
open(p,'w').write(s)
PY
python3 core.py
python3 - <<'PY'
import subprocess,time
t=time.time()
with open('synth.log','w') as f:
 r=subprocess.run(['yosys','-Q','-T','-p','read_rtlil core.il; synth_ecp5 -top top -json core.json; stat'],stdout=f,stderr=subprocess.STDOUT)
print('Exit',r.returncode,'seconds',time.time()-t)
print(open('synth.log').read()[-700:])
PY
python3 chains.py
```

<details>
<summary>Output (45 lines, click to open)</summary>

```text
[exit code 0]
RTLIL seconds 3.8075413703918457
Exit 0 seconds 40.519254207611084
    176 cells
      112   DP16KD
       64   MULT18X18D
    41907 submodules
     4829   CCU2C
       51   L6MUX21
    15258   LUT4
      659   PFUMX
    21110   TRELLIS_FF

2.52. Executing CHECK pass (checking for obvious problems).
Checking module top...
Found and reported 0 problems.

2.53. Executing JSON backend.

3. Printing statistics.

=== top ===

        +----------Local Count, excluding submodules.
        | 
    34661 wires
    78003 wire bits
    34661 public wires
    78003 public wire bits
       20 ports
      505 port bits
    42083 cells
     4829   CCU2C
      112   DP16KD
       51   L6MUX21
    15258   LUT4
       64   MULT18X18D
      659   PFUMX
    21110   TRELLIS_FF


Histogram: [(1, 4), (2, 21), (3, 105), (4, 90), (5, 27), (7, 6), (8, 245), (9, 147), (10, 48), (11, 12), (12, 3)]
Longest: [(12, 'slow_sum_6_0_TRELLIS_FF_Q_2_DI_CCU2C_S1'), (12, 'slow_sum_5_2_TRELLIS_FF_Q_2_DI_CCU2C_S1'), (12, 'slow_sum_5_0_TRELLIS_FF_Q_2_DI_CCU2C_S1'), (11, 'slow_sum_4_6_TRELLIS_FF_Q_1_DI_CCU2C_S0'), (11, 'slow_sum_4_4_TRELLIS_FF_Q_1_DI_CCU2C_S0'), (11, 'slow_sum_4_2_TRELLIS_FF_Q_2_DI_CCU2C_S1'), (11, 'slow_sum_4_0_TRELLIS_FF_Q_1_DI_CCU2C_S0'), (11, 'slow_sum_3_8_TRELLIS_FF_Q_1_DI_CCU2C_S0'), (11, 'slow_sum_3_6_TRELLIS_FF_Q_2_DI_CCU2C_S1'), (11, 'slow_sum_3_4_TRELLIS_FF_Q_2_DI_CCU2C_S1'), (11, 'slow_sum_3_2_TRELLIS_FF_Q_2_DI_CCU2C_S1'), (11, 'slow_sum_3_14_TRELLIS_FF_Q_2_DI_CCU2C_S1'), (11, 'slow_sum_3_12_TRELLIS_FF_Q_2_DI_CCU2C_S1'), (11, 'slow_sum_3_10_TRELLIS_FF_Q_2_DI_CCU2C_S1'), (11, 'slow_sum_3_0_TRELLIS_FF_Q_1_DI_CCU2C_S0'), (10, 'slow_sum_2_8_TRELLIS_FF_Q_1_DI_CCU2C_S0'), (10, 'slow_sum_2_6_TRELLIS_FF_Q_1_DI_CCU2C_S0'), (10, 'slow_sum_2_4_TRELLIS_FF_Q_1_DI_CCU2C_S0'), (10, 'slow_sum_2_30_TRELLIS_FF_Q_2_DI_CCU2C_S1'), (10, 'slow_sum_2_2_TRELLIS_FF_Q_1_DI_CCU2C_S0'), (10, 'slow_sum_2_28_TRELLIS_FF_Q_1_DI_CCU2C_S0'), (10, 'slow_sum_2_26_TRELLIS_FF_Q_2_DI_CCU2C_S1'), (10, 'slow_sum_2_24_TRELLIS_FF_Q_1_DI_CCU2C_S0'), (10, 'slow_sum_2_22_TRELLIS_FF_Q_1_DI_CCU2C_S0'), (10, 'slow_sum_2_20_TRELLIS_FF_Q_2_DI_CCU2C_S1')]
stderr:
[27 tool calls and 88 minutes left]
```

</details>

### Tool call 4

```bash
cat > test_add.py <<'PY'
import ast,random,textwrap,inspect
from amaranth import *
from amaranth.sim import Simulator
from core import SBCore
src=ast.parse(textwrap.dedent(inspect.getsource(SBCore.elaborate)))
node=next(n for n in src.body[0].body if isinstance(n,ast.FunctionDef) and n.name=='add_word')
class T(Elaboratable):
 def __init__(self):
  self.tests=[]
 def elaborate(self,p):
  m=Module()
  ns=dict(m=m,Signal=Signal,signed=signed,Const=Const)
  exec(ast.unparse(node),ns)
  for w in [25,26,27,32,33,38,48,49,52,57,67,70]:
   a=Signal(signed(w));b=Signal(signed(w))
   for sub in [False,True]:
    c=ns['add_word'](a,b,w,f'w{w}_{sub}',sub)
    self.tests.append((w,a,b,c,sub))
  return m
t=T();sim=Simulator(t);r=random.Random(42)
async def bench(ctx):
 for rep in range(1000):
  vals=[]
  for i in range(0,len(t.tests),2):
   w,a,b,_,_=t.tests[i]
   av=r.randrange(-(1<<(w-1)),1<<(w-1));bv=r.randrange(-(1<<(w-1)),1<<(w-1))
   if rep<7:
    av=[0,-1,1,-(1<<(w-1)),(1<<(w-1))-1,-(1<<16),(1<<16)][rep]
    bv=[0,1,-1,1,-1,-1,1][rep]
   ctx.set(a,av);ctx.set(b,bv);vals.append((av,bv))
  await ctx.delay(1e-9)
  for i,(w,a,b,c,sub) in enumerate(t.tests):
   av,bv=vals[i//2];expect=av-bv if sub else av+bv
   expect=((expect+(1<<(w-1)))&((1<<w)-1))-(1<<(w-1))
   assert ctx.get(c)==expect,(w,av,bv,sub,ctx.get(c),expect)
 print('Segmented signed add/subtract: all randomized and boundary cases passed')
sim.add_testbench(bench);sim.run()
for w in [57,65]:
 mask=(1<<w)-1
 for z in [-(1<<(w-1)), -131073,-131072,-65537,-65536,-65535,-1,0,1,65535,65536,65537,131072,(1<<(w-1))-1]+[r.randrange(-(1<<(w-1)),1<<(w-1)) for _ in range(10000)]:
  u=z&mask;sign=(u>>(w-1))&1
  above=(not sign) and (((u>>17)&((1<<(w-18))-1))!=0 or (((u>>16)&1) and (u&65535)!=0))
  below=sign and (((u>>16)&((1<<(w-17))-1))!=((1<<(w-17))-1))
  assert bool(above)==(z>65536) and bool(below)==(z< -65536)
print('Wall bit-reduction comparisons: all boundary and randomized cases passed')
PY
cat > test_core.py <<'PY'
import time
import numpy as np
from amaranth.sim import Simulator
from core import SBCore

def xs(x):
    x ^= (x << 13) & 0xffffffff
    x ^= x >> 17
    x ^= (x << 5) & 0xffffffff
    return x

def reference(J,h,n,steps,restarts,dt,c0,delta,a_step,seed):
    if n==0 or restarts==0:return 0,0
    r=seed or 0x6D2B79F5;best=None
    J=J[:n,:n].astype(np.int64);h=h[:n].astype(np.int64)
    for restart in range(restarts):
        x=[];y=[]
        while len(x)<n:
            r=xs(r);rx=r&16383;ry=(r>>16)&16383
            if rx<13107 and ry<13107:x.append(rx-6553);y.append(ry-6553)
        a=0
        for step in range(steps):
            s=np.array([1 if z>=0 else -1 for z in x],dtype=np.int64)
            field=(J@s+h).tolist();xx=[];yy=[]
            for i in range(n):
                f=((field[i]*c0)>>10)-((x[i]*((delta<<16)-a))>>30)
                yi=y[i]+((f*dt)>>14)
                xi=x[i]+((((yi*delta)>>14)*dt)>>14)
                if xi>65536:xi=65536;yi=0
                elif xi< -65536:xi= -65536;yi=0
                xx.append(xi);yy.append(yi)
            x,y=xx,yy;a+=a_step
        s=np.array([1 if z>=0 else -1 for z in x],dtype=np.int64)
        e=int(-sum(J[i,j]*s[i]*s[j] for i in range(n) for j in range(i+1,n))-h@s)
        bits=sum(1<<i for i in range(n) if s[i]>0)
        if best is None or e<best[0]:best=e,bits
    return best

rng=np.random.default_rng(123)
J1=np.triu(rng.integers(0,2,size=(256,256),dtype=np.int64),1)*-2208;J1+=J1.T
J2=np.triu(rng.integers(-32768,32768,size=(256,256),dtype=np.int64),1);J2+=J2.T
h=rng.integers(-32768,32768,size=256,dtype=np.int64)
base=dict(n=256,steps=10,restarts=3,dt=1638,c0=1200,delta=16384,a_step=1<<26,seed=12)
cases=[dict(n=1,steps=0,restarts=4),dict(n=3,steps=12),dict(n=4,steps=13),
       dict(n=5,steps=10,dt=-29000,c0=-29000,delta=-28000,a_step=-2147483648,seed=0),
       dict(n=65,steps=10,dt=30000,c0=32767,delta=30000,a_step=2147483647),
       dict(n=256,steps=15),dict(n=256,steps=0,restarts=8),dict(n=0),dict(restarts=0),
       dict(n=129,steps=8,restarts=2,dt=-32768,c0=-32768,delta=0,a_step=-2147483648)]

c=SBCore();t0=time.time();sim=Simulator(c);sim.add_clock(1e-6)
async def bench(ctx):
    async def load(target,data):
        ctx.set(c.ld_target,target);ctx.set(c.ld_en,1)
        for index,value in enumerate(data):
            ctx.set(c.ld_index,index);ctx.set(c.ld_data,int(value));await ctx.tick()
        ctx.set(c.ld_index,len(data));ctx.set(c.ld_data,1234);await ctx.tick()
        ctx.set(c.ld_en,0)
        print('loaded',target,len(data),'elapsed',time.time()-t0,flush=True)
    async def run(J,p,desc):
        for key,value in p.items():
            ctx.set(getattr(c,{'n':'n_spins','steps':'n_steps','restarts':'n_restarts'}.get(key,key)),value)
        expected=reference(J,h,**p)
        ctx.set(c.start,1);await ctx.tick();ctx.set(c.start,0)
        assert ctx.get(c.busy) and not ctx.get(c.done)
        count=0
        while not ctx.get(c.done):
            await ctx.tick();count+=1
            assert count<100000
        actual=ctx.get(c.best_energy),ctx.get(c.spins)
        assert actual==expected,(desc,p,actual,expected)
        assert ctx.get(c.cycles)==count and not ctx.get(c.busy)
        for _ in range(3):
            await ctx.tick()
            assert ctx.get(c.done) and ctx.get(c.cycles)==count
        print('PASS',desc,'n',p['n'],'steps',p['steps'],'restarts',p['restarts'],'cycles',count,'energy',actual[0],flush=True)
        return count
    await load(1,h)
    await load(0,J1.ravel())
    for k,overrides in enumerate(cases):await run(J1,base|overrides,'uniform-'+str(k))
    fast_cycles=await run(J1,base,'uniform-full')
    ctx.set(c.ld_target,0);ctx.set(c.ld_en,1);ctx.set(c.ld_index,567);ctx.set(c.ld_data,int(J1.ravel()[567]));await ctx.tick();ctx.set(c.ld_en,0)
    slow_cycles=await run(J1,base,'uniform-invalidated')
    assert slow_cycles>fast_cycles*2,(slow_cycles,fast_cycles)
    print('ALL PASSED elapsed',time.time()-t0,flush=True)
sim.add_testbench(bench);sim.run()
PY
python3 test_add.py
python3 -u test_core.py
```

<details>
<summary>Output (20 lines, click to open)</summary>

```text
[exit code 0]
Segmented signed add/subtract: all randomized and boundary cases passed
Wall bit-reduction comparisons: all boundary and randomized cases passed
loaded 1 256 elapsed 1.408024549484253
loaded 0 65536 elapsed 128.39622712135315
PASS uniform-0 n 1 steps 0 restarts 4 cycles 61 energy -22227
PASS uniform-1 n 3 steps 12 restarts 3 cycles 1001 energy -36547
PASS uniform-2 n 4 steps 13 restarts 3 cycles 1083 energy -48172
PASS uniform-3 n 5 steps 10 restarts 3 cycles 877 energy -68650
PASS uniform-4 n 65 steps 10 restarts 3 cycles 1654 energy -1050196
PASS uniform-5 n 256 steps 15 restarts 3 cycles 5417 energy -4492393
PASS uniform-6 n 256 steps 0 restarts 8 cycles 3796 energy -599463
PASS uniform-7 n 0 steps 10 restarts 3 cycles 1 energy 0
PASS uniform-8 n 256 steps 10 restarts 0 cycles 1 energy 0
PASS uniform-9 n 129 steps 8 restarts 2 cycles 1428 energy -227932
PASS uniform-full n 256 steps 10 restarts 3 cycles 4082 energy -4113447
PASS uniform-invalidated n 256 steps 10 restarts 3 cycles 18965 energy -4113447
ALL PASSED elapsed 283.9334144592285
stderr:
[26 tool calls and 83 minutes left]
```

</details>

### Tool call 5

```bash
python3 - <<'PY'
s=open('test_core.py').read()
a=s.index('    await load(1,h)');b=s.index("    print('ALL PASSED",a)
s=s[:a]+'''    await load(1,h)
    await load(0,J2.ravel())
    for k in [0,1,3,4,5,6,9]:
        await run(J2,base|cases[k],'arbitrary-'+str(k))
    J3=np.zeros((256,256),dtype=np.int64)
    J3[254,255]=32767;J3[255,254]=32767
    await load(0,J3.ravel())
    await run(J3,base|dict(n=255,steps=11,restarts=3),'last-edge-inactive')
    await run(J3,base|dict(n=256,steps=11,restarts=3,dt=-32768,c0=-32768,delta=-32768,a_step=2147483647),'last-edge-active')
    J3[:]=0
    await load(0,J3.ravel())
    await run(J3,base|dict(n=256,steps=10,restarts=3),'zero-matrix')
'''+s[b:]
open('test_more.py','w').write(s)
PY
python3 -u test_more.py
```

<details>
<summary>Output (18 lines, click to open)</summary>

```text
[exit code 0]
loaded 1 256 elapsed 1.402534008026123
loaded 0 65536 elapsed 143.02791547775269
PASS arbitrary-0 n 1 steps 0 restarts 4 cycles 77 energy -22227
PASS arbitrary-1 n 3 steps 12 restarts 3 cycles 1313 energy -19203
PASS arbitrary-3 n 5 steps 10 restarts 3 cycles 1240 energy -186020
PASS arbitrary-4 n 65 steps 10 restarts 3 cycles 5482 energy -6218427
PASS arbitrary-5 n 256 steps 15 restarts 3 cycles 27065 energy -45972547
PASS arbitrary-6 n 256 steps 0 restarts 8 cycles 7404 energy -2750425
PASS arbitrary-9 n 129 steps 8 restarts 2 cycles 5532 energy -4042848
loaded 0 65536 elapsed 441.9419343471527
PASS last-edge-inactive n 255 steps 11 restarts 3 cycles 4344 energy -3785286
PASS last-edge-active n 256 steps 11 restarts 3 cycles 4349 energy -282620
loaded 0 65536 elapsed 589.8107514381409
PASS zero-matrix n 256 steps 10 restarts 3 cycles 4082 energy -3790281
ALL PASSED elapsed 606.177717924118
stderr:
[25 tool calls and 73 minutes left]
```

</details>

## Final answer

```python
    def elaborate(self, platform):
        m = Module()
        from amaranth import Const

        LANES, LB = 4, 2
        XF, XW, YW, FW = 16, 18, 52, 38
        ONE = 1 << XF

        def delay(v, clocks, name, reset_less=True):
            for k in range(clocks):
                q = Signal(v.shape(), name=f"{name}_{k}",
                           reset_less=reset_less)
                m.d.sync += q.eq(v)
                v = q
            return v

        def add_word(a, b, width, name, subtract=False):
            # Exact modular arithmetic with short physical carry chains.
            # Lookahead connects the 16-bit chunks without introducing
            # additional pipeline stages or changing numerical results.
            aa = Signal(signed(width), name=name + "_a")
            bb = Signal(signed(width), name=name + "_b")
            out = Signal(signed(width), name=name + "_out")
            m.d.comb += [aa.eq(a), bb.eq(b)]

            if width <= 24:
                m.d.comb += out.eq(aa - bb if subtract else aa + bb)
            else:
                bv = ~bb if subtract else bb
                carry = Const(1 if subtract else 0, 1)
                for lo in range(0, width, 16):
                    hi = min(lo + 16, width)
                    bits = hi - lo
                    part = Signal(bits + 1, name=f"{name}_part{lo}")
                    nxt = Signal(name=f"{name}_carry{hi}")
                    m.d.comb += [
                        part.eq(aa[lo:hi] + bv[lo:hi]),
                        out[lo:hi].eq(part[:bits] + carry),
                        nxt.eq(part[bits] |
                               (part[:bits].all() & carry)),
                    ]
                    carry = nxt
            return out

        def multiply(a, b, name):
            # Registered <=18x18 products and a registered reduction tree.
            if len(a) < len(b):
                a, b = b, a
            assert len(b) <= 18
            width = len(a) + len(b)
            parts = []
            offset = 0

            while len(a) - offset > 18:
                limb = Cat(a[offset:offset + 17],
                           Const(0, 1)).as_signed()
                p = Signal(signed(18 + len(b)),
                           name=f"{name}_p{offset}", reset_less=True)
                m.d.sync += p.eq(limb * b)
                parts.append((p, offset))
                offset += 17

            limb = a[offset:].as_signed()
            p = Signal(signed(len(limb) + len(b)),
                       name=f"{name}_p{offset}", reset_less=True)
            m.d.sync += p.eq(limb * b)
            parts.append((p, offset))

            level = []
            for p, shift in parts:
                q = Signal(signed(width), name=f"{name}_shift{shift}")
                m.d.comb += q.eq(p << shift)
                level.append(q)

            latency = 1
            while len(level) > 1:
                nxt = []
                for k in range(0, len(level), 2):
                    q = Signal(signed(width),
                               name=f"{name}_s{latency}_{k}",
                               reset_less=True)
                    if k + 1 < len(level):
                        m.d.sync += q.eq(add_word(
                            level[k], level[k + 1], width,
                            f"{name}_add{latency}_{k}"
                        ))
                    else:
                        m.d.sync += q.eq(level[k])
                    nxt.append(q)
                level = nxt
                latency += 1
            return level[0], latency

        def reduce_tree(terms, tag, name, four_way=False):
            level = 0
            while len(terms) > 1:
                nxt = []
                stride = 4 if four_way else 2
                for k in range(0, len(terms), stride):
                    width = len(terms[k]) + (2 if four_way else 1)
                    q = Signal(signed(width),
                               name=f"{name}_{level}_{k}",
                               reset_less=True)
                    if four_way:
                        m.d.sync += q.eq(
                            (terms[k] + terms[k + 1]) +
                            (terms[k + 2] + terms[k + 3])
                        )
                    else:
                        m.d.sync += q.eq(add_word(
                            terms[k], terms[k + 1], width,
                            f"{name}_add{level}_{k}"
                        ))
                    nxt.append(q)
                terms = nxt
                tag = delay(tag, 1, f"{name}_tag{level}", False)
                level += 1
            return terms[0], tag

        active_n = Signal(9)
        steps, restarts = Signal(16), Signal(8)
        dt, c0, delta = (Signal(signed(16)) for _ in range(3))
        a_step = Signal(signed(32))
        pump, spring = Signal(signed(48)), Signal(signed(49))
        pump_next = add_word(pump, a_step, 48, "pump_next")
        spring_next = add_word(
            delta << (PUMP_FRAC - FXP_FRAC), pump, 49,
            "spring_next", True
        )

        active_mask, signs = Signal(N_SPINS), Signal(N_SPINS)
        next_signs = [
            Signal(N_SPINS // LANES, name=f"next_signs_{k}")
            for k in range(LANES)
        ]
        step_no, restart_no = Signal(16), Signal(8)
        have_best = Signal()
        use_fast = Signal()
        common = Signal(signed(16))
        scan_row = Signal(8)
        scan_half = Signal()
        scan_energy = Signal()
        fast_en, slow_en = Signal(), Signal()
        m.d.comb += [fast_en.eq(0), slow_en.eq(0)]

        # Preserve every J entry in 64 full-depth BRAM banks.
        j_write = (
            self.ld_en & ~self.ld_target & (self.ld_index < J_COUNT)
        )
        jr = []
        for bank in range(64):
            mem = Memory(shape=32, depth=512, init=[],
                         attrs={"ram_style": "block"})
            m.submodules[f"j_{bank}"] = mem
            wp = mem.write_port(granularity=16)
            rp = mem.read_port()
            selected = j_write & (self.ld_index[1:7] == bank)
            m.d.comb += [
                wp.addr.eq(self.ld_index[7:16]),
                wp.data.eq(Cat(self.ld_data, self.ld_data)),
                wp.en.eq(Cat(selected & ~self.ld_index[0],
                             selected & self.ld_index[0])),
                rp.addr.eq(Cat(scan_half, scan_row)),
                rp.en.eq(slow_en),
            ]
            jr.append(rp)

        # Optional exact common-weight cache. Partial, indexed, or
        # nonuniform loads fall back to the full matrix above.
        cache_valid = Signal()
        loading, load_good, uniform, saw_nonzero = (
            Signal() for _ in range(4)
        )
        expected_index = Signal(17)
        loaded_common = Signal(signed(16))
        row_bits = Signal(N_SPINS, reset_less=True)
        pushed_bits = Cat(row_bits[1:], self.ld_data != 0)

        with m.If(j_write):
            m.d.sync += [
                row_bits.eq(pushed_bits),
                cache_valid.eq(0),
            ]
            with m.If(self.ld_index == 0):
                m.d.sync += [
                    loading.eq(1),
                    load_good.eq(1),
                    uniform.eq(1),
                    expected_index.eq(1),
                    loaded_common.eq(self.ld_data),
                    saw_nonzero.eq(self.ld_data != 0),
                ]
            with m.Else():
                m.d.sync += expected_index.eq(self.ld_index + 1)
                with m.If(~loading |
                          (self.ld_index != expected_index)):
                    m.d.sync += load_good.eq(0)

                with m.If(self.ld_data != 0):
                    with m.If(~saw_nonzero):
                        m.d.sync += [
                            loaded_common.eq(self.ld_data),
                            saw_nonzero.eq(1),
                        ]
                    with m.Elif(self.ld_data != loaded_common):
                        m.d.sync += uniform.eq(0)

                with m.If(self.ld_index == J_COUNT - 1):
                    m.d.sync += [
                        cache_valid.eq(
                            loading & load_good & uniform &
                            (self.ld_index == expected_index) &
                            ((self.ld_data == 0) | ~saw_nonzero |
                             (self.ld_data == loaded_common))
                        ),
                        loading.eq(0),
                    ]

        cache_reads = []
        h_reads, x_reads, y_reads = [], [], []
        x_writes, y_writes = [], []

        for lane in range(LANES):
            cm = Memory(shape=N_SPINS, depth=N_SPINS // LANES,
                        init=[], attrs={"ram_style": "block"})
            hm = Memory(shape=signed(16), depth=N_SPINS // LANES,
                        init=[], attrs={"ram_style": "block"})
            xm = Memory(shape=signed(XW), depth=N_SPINS // LANES,
                        init=[], attrs={"ram_style": "block"})
            ym = Memory(shape=signed(YW), depth=N_SPINS // LANES,
                        init=[], attrs={"ram_style": "block"})
            m.submodules[f"mask_{lane}"] = cm
            m.submodules[f"h_{lane}"] = hm
            m.submodules[f"x_{lane}"] = xm
            m.submodules[f"y_{lane}"] = ym

            cw, cr = cm.write_port(), cm.read_port()
            hw, hr = hm.write_port(), hm.read_port()
            xw, xr = xm.write_port(), xm.read_port()
            yw, yr = ym.write_port(), ym.read_port()
            m.d.comb += [
                cw.en.eq(
                    j_write & (self.ld_index[:8] == 255) &
                    (self.ld_index[8:8 + LB] == lane)
                ),
                cw.addr.eq(self.ld_index[8 + LB:16]),
                cw.data.eq(pushed_bits),
                cr.addr.eq(scan_row[LB:]),
                cr.en.eq(fast_en),
                hw.en.eq(
                    self.ld_en & self.ld_target &
                    (self.ld_index < H_COUNT) &
                    (self.ld_index[:LB] == lane)
                ),
                hw.addr.eq(self.ld_index[LB:8]),
                hw.data.eq(self.ld_data),
            ]
            cache_reads.append(cr)
            h_reads.append(hr)
            x_reads.append(xr)
            y_reads.append(yr)
            x_writes.append(xw)
            y_writes.append(yw)

        # Generic path: 128 coefficients/clock, two clocks/row.
        # Slow tag: row[7:0], final_row, energy_mode, half, valid.
        slow_tag = delay(
            Cat(scan_row, scan_row == active_n - 1,
                scan_energy, scan_half, slow_en),
            1, "slow_read", False
        )
        slow_signs = signs.word_select(slow_tag[10], 128)
        slow_active = active_mask.word_select(slow_tag[10], 128)
        terms = []

        for j in range(128):
            v = jr[j // 2].data[
                16 * (j % 2):16 * (j % 2 + 1)
            ].as_signed()
            q = Signal(signed(17), name=f"slow_term_{j}",
                       reset_less=True)
            m.d.sync += q.eq(
                Mux(slow_active[j], Mux(slow_signs[j], v, -v), 0)
            )
            terms.append(q)

        slow_tag = delay(slow_tag, 1, "slow_terms", False)
        slow_sum, slow_tag = reduce_tree(terms, slow_tag, "slow_sum")
        first_half = Signal(signed(24), reset_less=True)
        with m.If(slow_tag[11] & ~slow_tag[10]):
            m.d.sync += first_half.eq(slow_sum)

        # Signed 25-bit full sums include the +256*32768 endpoint.
        full_sum = add_word(
            first_half, slow_sum, 25, "full_row_sum"
        )

        wb_last_flags = []
        energy_last_flags = []
        energy_accs = []

        for lane in range(LANES):
            prefix = f"lane{lane}"
            row_index = Cat(Const(lane, LB), scan_row[LB:])

            # Fast tag: row[7:0], final_row, energy_mode, valid.
            fast_tag = delay(
                Cat(row_index, row_index == active_n - 1,
                    scan_energy, fast_en & (row_index < active_n)),
                1, prefix + "_read", False
            )
            terms = []
            for j in range(N_SPINS):
                q = Signal(signed(2), name=f"{prefix}_term{j}",
                           reset_less=True)
                m.d.sync += q.eq(
                    Mux(cache_reads[lane].data[j] & active_mask[j],
                        Mux(signs[j], 1, -1), 0)
                )
                terms.append(q)

            fast_tag = delay(
                fast_tag, 1, prefix + "_terms", False
            )
            signed_count, fast_tag = reduce_tree(
                terms, fast_tag, prefix + "_count", True
            )

            request_tag = Signal(11)
            m.d.comb += request_tag.eq(
                Mux(
                    use_fast, fast_tag,
                    Cat(
                        slow_tag[:10],
                        slow_tag[11] & slow_tag[10] &
                        (slow_tag[:LB] == lane)
                    )
                )
            )
            for rp in (h_reads[lane], x_reads[lane], y_reads[lane]):
                m.d.comb += [
                    rp.en.eq(request_tag[10]),
                    rp.addr.eq(request_tag[LB:8]),
                ]

            row_tag = delay(
                request_tag, 1, prefix + "_row_tag", False
            )
            row_sum = Signal(signed(25), name=prefix + "_row_sum",
                             reset_less=True)

            # Exact common-weight factorization; signs remain frozen
            # throughout the entire step in both execution paths.
            m.d.sync += row_sum.eq(
                Mux(use_fast, signed_count * common, full_sum)
            )

            field = Signal(signed(25), name=prefix + "_field",
                           reset_less=True)
            x = Signal(signed(XW), name=prefix + "_x",
                       reset_less=True)
            y = Signal(signed(YW), name=prefix + "_y",
                       reset_less=True)
            tag = Signal(10, name=prefix + "_tag")
            m.d.sync += [
                field.eq(add_word(
                    row_sum, h_reads[lane].data, 25,
                    prefix + "_field_add"
                )),
                x.eq(x_reads[lane].data),
                y.eq(y_reads[lane].data),
                tag.eq(Cat(row_tag[:9],
                           row_tag[10] & ~row_tag[9])),
            ]

            cp, cl = multiply(field, c0, prefix + "_coupling")
            sp, sl = multiply(x, spring, prefix + "_spring")
            latency = max(cl, sl)
            cp = delay(cp, latency - cl, prefix + "_cp_align")
            sp = delay(sp, latency - sl, prefix + "_sp_align")
            x = delay(x, latency, prefix + "_force_x")
            y = delay(y, latency, prefix + "_force_y")
            tag = delay(tag, latency, prefix + "_force_tag", False)

            force = Signal(signed(FW), name=prefix + "_force",
                           reset_less=True)
            m.d.sync += force.eq(add_word(
                cp >> (FXP_FRAC + C0_FRAC - XF),
                sp >> PUMP_FRAC,
                FW, prefix + "_force_sub", True
            ))
            x = delay(x, 1, prefix + "_sub_x")
            y = delay(y, 1, prefix + "_sub_y")
            tag = delay(tag, 1, prefix + "_sub_tag", False)

            dy, latency = multiply(force, dt, prefix + "_force_dt")
            x = delay(x, latency, prefix + "_dy_x")
            y = delay(y, latency, prefix + "_dy_y")
            tag = delay(tag, latency, prefix + "_dy_tag", False)

            new_y = Signal(signed(YW), name=prefix + "_new_y",
                           reset_less=True)
            m.d.sync += new_y.eq(add_word(
                y, dy >> FXP_FRAC, YW, prefix + "_momentum_add"
            ))
            x = delay(x, 1, prefix + "_new_y_x")
            tag = delay(tag, 1, prefix + "_new_y_tag", False)

            # Position uses the newly updated momentum.
            yd, latency = multiply(new_y, delta, prefix + "_y_delta")
            x = delay(x, latency, prefix + "_yd_x")
            y = delay(new_y, latency, prefix + "_yd_y")
            tag = delay(tag, latency, prefix + "_yd_tag", False)

            velocity = Signal(signed(YW + 16 - FXP_FRAC),
                              name=prefix + "_velocity")
            m.d.comb += velocity.eq(yd >> FXP_FRAC)
            dx, latency = multiply(
                velocity, dt, prefix + "_velocity_dt"
            )
            x = delay(x, latency, prefix + "_dx_x")
            y = delay(y, latency, prefix + "_dx_y")
            tag = delay(tag, latency, prefix + "_dx_tag", False)

            CW = YW + 2 * (16 - FXP_FRAC) + 1
            candidate = Signal(signed(CW),
                               name=prefix + "_candidate",
                               reset_less=True)
            m.d.sync += candidate.eq(add_word(
                x, dx >> FXP_FRAC, CW, prefix + "_position_add"
            ))
            y = delay(y, 1, prefix + "_wall_y")
            tag = delay(tag, 1, prefix + "_wall_tag", False)

            # Strict comparisons against +/-ONE using bit reductions,
            # avoiding long carry macros on the wide candidate.
            above = (
                ~candidate[-1] &
                (candidate[XF + 1:-1].any() |
                 (candidate[XF] & candidate[:XF].any()))
            )
            below = candidate[-1] & ~candidate[XF:-1].all()
            wall = above | below
            m.d.comb += [
                x_writes[lane].en.eq(tag[9]),
                x_writes[lane].addr.eq(tag[LB:8]),
                x_writes[lane].data.eq(
                    Mux(above, ONE, Mux(below, -ONE, candidate))
                ),
                y_writes[lane].en.eq(tag[9]),
                y_writes[lane].addr.eq(tag[LB:8]),
                y_writes[lane].data.eq(Mux(wall, 0, y)),
            ]
            with m.If(tag[9]):
                m.d.sync += next_signs[lane].bit_select(
                    tag[LB:8], 1
                ).eq(candidate >= 0)
            wb_last_flags.append(tag[9] & tag[8])

            ef = Signal(signed(26), name=prefix + "_ef",
                        reset_less=True)
            es = Signal(name=prefix + "_es", reset_less=True)
            et = Signal(2, name=prefix + "_et")
            m.d.sync += [
                ef.eq(add_word(
                    row_sum, h_reads[lane].data << 1, 26,
                    prefix + "_energy_field"
                )),
                es.eq(signs.bit_select(row_tag[:8], 1)),
                et.eq(Cat(row_tag[8],
                          row_tag[10] & row_tag[9])),
            ]
            term = Signal(signed(27), name=prefix + "_energy_term",
                          reset_less=True)
            neg_ef = add_word(
                Const(0, 1), ef, 27, prefix + "_energy_neg", True
            )
            m.d.sync += term.eq(Mux(es, neg_ef, ef))
            et = delay(et, 1, prefix + "_energy_tag", False)

            acc = Signal(signed(34), name=prefix + "_energy_acc")
            esum = add_word(acc, term, 34, prefix + "_energy_add")
            with m.If(et[1]):
                m.d.sync += acc.eq(esum)
            energy_accs.append(acc)
            energy_last_flags.append(et[1] & et[0])

        # E = -1/2 sum_i s_i (sum_j J_ij s_j + 2*h_i).
        # Symmetric zero-diagonal J makes this the requested energy.
        energy_total, _ = reduce_tree(
            energy_accs, Const(0, 1), "energy_total"
        )
        evaluated_energy = Signal(signed(32))
        m.d.comb += evaluated_energy.eq(energy_total >> 1)
        energy_difference = add_word(
            evaluated_energy, self.best_energy, 33,
            "best_comparison", True
        )
        energy_wait = Signal(range(LB + 1))
        all_next_signs = Cat(
            next_signs[j % LANES][j // LANES]
            for j in range(N_SPINS)
        )

        # Rejection sampling over the representable Q16 initialization
        # grid in [-0.1, 0.1]; continue the stream across restarts.
        rng = Signal(32)
        r1, r2, r3 = Signal(32), Signal(32), Signal(32)
        m.d.comb += [
            r1.eq(rng ^ (rng << 13)),
            r2.eq(r1 ^ (r1 >> 17)),
            r3.eq(r2 ^ (r2 << 5)),
        ]
        rx, ry = r3[:14], r3[16:30]
        ix, iy = Signal(signed(XW)), Signal(signed(XW))
        m.d.comb += [
            ix.eq(Cat(rx, Const(0, 1)).as_signed() - 6553),
            iy.eq(Cat(ry, Const(0, 1)).as_signed() - 6553),
        ]
        init_row = Signal(8)

        cycles_next = add_word(
            self.cycles, Const(1, 32), 32, "cycles_next"
        )
        with m.If(self.busy):
            m.d.sync += self.cycles.eq(cycles_next)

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
                        init_row.eq(0),
                        rng.eq(Mux(self.seed == 0, 0x6D2B79F5,
                                   self.seed)),
                        use_fast.eq(cache_valid & ~j_write),
                        common.eq(loaded_common),
                    ]
                    for v in next_signs:
                        m.d.sync += v.eq(0)
                    for j in range(N_SPINS):
                        m.d.sync += active_mask[j].eq(
                            j < self.n_spins
                        )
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
                    for lane in range(LANES):
                        with m.If(init_row[:LB] == lane):
                            m.d.comb += [
                                x_writes[lane].en.eq(1),
                                x_writes[lane].addr.eq(init_row[LB:]),
                                x_writes[lane].data.eq(ix),
                                y_writes[lane].en.eq(1),
                                y_writes[lane].addr.eq(init_row[LB:]),
                                y_writes[lane].data.eq(iy),
                            ]
                    m.d.sync += signs.bit_select(
                        init_row, 1
                    ).eq(ix >= 0)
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
                    scan_half.eq(0),
                    scan_energy.eq(0),
                    spring.eq(spring_next),
                ]
                m.next = "SCAN"

            with m.State("ENERGY_BEGIN"):
                m.d.sync += [
                    scan_row.eq(0),
                    scan_half.eq(0),
                    scan_energy.eq(1),
                ]
                for acc in energy_accs:
                    m.d.sync += acc.eq(0)
                m.next = "SCAN"

            with m.State("SCAN"):
                complete = Signal()
                m.d.comb += complete.eq(0)
                with m.If(use_fast):
                    m.d.comb += fast_en.eq(1)
                    with m.If(scan_row + LANES >= active_n):
                        m.d.comb += complete.eq(1)
                    with m.Else():
                        m.d.sync += scan_row.eq(scan_row + LANES)
                with m.Else():
                    m.d.comb += slow_en.eq(1)
                    m.d.sync += scan_half.eq(~scan_half)
                    with m.If(scan_half):
                        with m.If(scan_row == active_n - 1):
                            m.d.comb += complete.eq(1)
                        with m.Else():
                            m.d.sync += scan_row.eq(scan_row + 1)
                with m.If(complete):
                    with m.If(scan_energy):
                        m.next = "ENERGY_DRAIN"
                    with m.Else():
                        m.next = "STEP_DRAIN"

            with m.State("STEP_DRAIN"):
                with m.If(Cat(wb_last_flags).any()):
                    m.next = "STEP_END"

            with m.State("STEP_END"):
                # All position/momentum/sign writes have completed.
                m.d.sync += [
                    signs.eq(all_next_signs),
                    pump.eq(pump_next),
                    step_no.eq(step_no + 1),
                ]
                with m.If(step_no + 1 >= steps):
                    m.next = "ENERGY_BEGIN"
                with m.Else():
                    m.next = "STEP_BEGIN"

            with m.State("ENERGY_DRAIN"):
                with m.If(Cat(energy_last_flags).any()):
                    m.d.sync += energy_wait.eq(LB - 1)
                    m.next = "ENERGY_SUM"

            with m.State("ENERGY_SUM"):
                with m.If(energy_wait == 0):
                    m.next = "CHECK"
                with m.Else():
                    m.d.sync += energy_wait.eq(energy_wait - 1)

            with m.State("CHECK"):
                with m.If(~have_best | energy_difference[-1]):
                    m.d.sync += [
                        self.best_energy.eq(evaluated_energy),
                        self.spins.eq(signs & active_mask),
                        have_best.eq(1),
                    ]
                with m.If(restart_no + 1 >= restarts):
                    m.d.sync += [self.done.eq(1), self.busy.eq(0)]
                    m.next = "IDLE"
                with m.Else():
                    m.d.sync += [
                        restart_no.eq(restart_no + 1),
                        init_row.eq(0),
                        step_no.eq(0),
                        pump.eq(0),
                        signs.eq(0),
                    ]
                    for v in next_signs:
                        m.d.sync += v.eq(0)
                    m.next = "INIT"

        return m
```
