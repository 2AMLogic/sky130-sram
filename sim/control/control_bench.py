"""Compose the control-block decks and grade their ngspice samples."""

from itertools import pairwise
import math

from harness.sram_graders import crossings

NS = 1e-9
ROWS = 128
RAMP_NS = 0.47           # 0-100 % input ramp (condition A: 0.282 ns, 20-80 %)
CLK_RISE_NS = 1.0        # start of the CLK ramp within each 10 ns cycle
MIN_WIDTH_NS = 2.0
MIN_DIFF_V = 0.100
ACCESS_LIMIT_NS = 5.0
REF_OVERDRIVE_V = 0.010  # sense-amplifier reserve of the target spec
WIRE_FF = 44             # assumed lumped wire on each array-wide control net

# One entry per 10 ns cycle: (kind, expected data). Deselected cycles move the
# address to row 127 and the other column, so every access but the last starts
# with a full address change.
CYCLES = [("idle", None), ("read", 1), ("idle", None), ("write", 0), ("idle", None),
          ("read", 0), ("idle", None), ("write", 1), ("read", 1), ("idle", None)]

SIGNALS = ["clk", "en", "pre_b", "sae", "wr", "sel", "near0", "far0", "wlother",
           "bl0", "blb0", "bl1", "blb1", "io", "iob", "cq", "cqb", "dout", "dref"]


def levels(cycle):
    """Register D levels held for one cycle."""
    kind, data = CYCLES[cycle]
    idle = kind == "idle"
    return {"csb": int(idle), "web": int(kind != "write"), "din": int(data or 0) if kind == "write" else 0,
            "a7": int(idle), **{f"a{i}": int(idle) for i in range(7)}}


def pwl(values, vdd):
    """A source that moves to the next cycle's value in the preceding low phase."""
    points, last = [f"0 {values[0] * vdd:g}"], values[0]
    for cycle, value in enumerate(values[1:], 1):
        if value != last:
            start = 10 * (cycle - 1) + 7
            points += [f"{start:g}n {last * vdd:g}", f"{start + RAMP_NS:g}n {value * vdd:g}"]
            last = value
    return "PWL(" + " ".join(points) + ")" if len(points) > 1 else f"{values[0] * vdd:g}"


def ref_inputs(vdd):
    """Ideal inputs of the reserve-overdrive sense amplifier.

    It senses a large opposite state first, then +/-10 mV in alternation, so
    every graded decision has to flip the output.
    """
    reads = [c for c, (kind, _) in enumerate(CYCLES) if kind == "read"]
    diff = [0.4] * len(CYCLES)
    for index, cycle in enumerate(reads):
        data = CYCLES[cycle][1]
        magnitude = 0.4 if index == 0 else REF_OVERDRIVE_V
        for later in range(cycle, len(CYCLES)):
            diff[later] = magnitude if data else -magnitude
    common = vdd - 0.05
    out = []
    for name, sign in (("refp", 1), ("refn", -1)):
        points, last = [f"0 {common + sign * diff[0] / 2:.4f}"], diff[0]
        for cycle, value in enumerate(diff[1:], 1):
            if value != last:
                start = 10 * (cycle - 1) + 7
                points += [f"{start:g}n {common + sign * last / 2:.4f}",
                           f"{start + 0.1:g}n {common + sign * value / 2:.4f}"]
                last = value
        out.append(f"V{name} {name} 0 PWL({' '.join(points)})")
    return out


def deck(point, models, control="control.spice", title="control"):
    vdd = point.vdd
    rows = range(ROWS)
    pins = " ".join(f"near{i}" for i in reversed(rows))
    address = " ".join(f"qa{i}" for i in reversed(range(7)))
    lines = [
        f"* {title} {point.corner_id} | self-timed control with one loaded column, pre-layout",
        f'.lib "$PDK_ROOT/{models.variant}/{models.model_lib_rel}" {point.corner.name}',
        f".temp {point.temp_c:g}", ".option scale=1u",
        ".include input_path.spice", ".include row_decoder.spice", ".include wordline.spice",
        ".include precharge.spice", ".include column_mux.spice", ".include write_driver.spice",
        ".include sense_amp.spice", f".include {control}",
        f"Vdd vdd 0 {vdd}",
        f"Vclk clk 0 PULSE(0 {vdd} {CLK_RISE_NS}n {RAMP_NS}n {RAMP_NS}n {5 - RAMP_NS:g}n 10n)",
        "* Input registers on the buffered clock. 46 register clock pins in all.",
        "Xck clk clki vdd 0 clock_buffer",
    ]
    names = ["csb", "web", "din", "a7", *[f"a{i}" for i in range(7)]]
    for name in names:
        lines.append(f"V{name} d{name} 0 {pwl([levels(c)[name] for c in range(len(CYCLES))], vdd)}")
        lines.append(f"Xr{name} d{name} clki q{name} vdd 0 input_register")
    lines += [
        "Vclkrep drep 0 0",
        f"Xrclk drep clki qrep vdd 0 input_register m={46 - len(names)}",
        "* Control block under test.",
        "Xctl clki qcsb qweb qa7 en pre_b sae wr sel vdd 0 control",
        *[f"Cw{net} {net} 0 {WIRE_FF}f" for net in ("pre_b", "sae", "wr", "sel")],
        "* Row path: every decoder gate; rows 0 and 127 carry the word-line RC.",
        f"Xdec {address} en", f"+ {pins} vdd 0 row_decoder",
        f"Xwl0 near0 far0 {' '.join(['vdd'] * 8)} wordline",
        f"Xwl127 near127 far127 {' '.join(['vdd'] * 8)} wordline",
    ]
    # Highest of every unselected word line, row 127 at its far end.
    others = [f"v(near{i})" for i in range(1, ROWS - 1)] + ["v(far127)"]
    while len(others) > 1:
        others = [f"max({others[i]},{others[i + 1]})" if i + 1 < len(others) else others[i]
                  for i in range(0, len(others), 2)]
    lines += [
        f"Bwlother wlother 0 V={others[0]}",
        "* One 6T cell (DR-0001 candidate widths) at the far end of word line 0.",
        "XPGL bl0 far0 cq 0 sky130_fd_pr__nfet_01v8 w=0.42 l=0.15",
        "XPDL cq cqb 0 0 sky130_fd_pr__nfet_01v8 w=0.84 l=0.15",
        "XPUL cq cqb vdd vdd sky130_fd_pr__pfet_01v8 w=0.42 l=0.15",
        "XPGR blb0 far0 cqb 0 sky130_fd_pr__nfet_01v8 w=0.42 l=0.15",
        "XPDR cqb cq 0 0 sky130_fd_pr__nfet_01v8 w=0.84 l=0.15",
        "XPUR cqb cq vdd vdd sky130_fd_pr__pfet_01v8 w=0.42 l=0.15",
        f".ic v(cq)={vdd} v(cqb)=0",
        "* Two observed bitline pairs; 62 more prechargers and 31 more muxes load the nets.",
        *[f"C{net} {net} 0 65f" for net in ("bl0", "blb0", "bl1", "blb1")],
        "Cio io 0 5f", "Ciob iob 0 5f",
        "Xpre0 pre_b bl0 blb0 vdd precharge", "Xpre1 pre_b bl1 blb1 vdd precharge",
        "Xprerep pre_b vdd vdd vdd precharge m=62",
        "Xmux sel bl0 blb0 bl1 blb1 io iob vdd 0 column_mux",
        "Xmuxrep sel vdd vdd vdd vdd vdd vdd vdd 0 column_mux m=31",
        "Xwd wr vdd qdin io iob vdd 0 write_driver",
        "Xwdrep wr vdd qdin 0 0 vdd 0 write_driver m=31",
        "* The column's sense amplifier, the reserve-overdrive one, and 30 as load.",
        "Xsa io iob sae vdd 0 sap san dout sense_amp",
        "Xsaref refp refn sae vdd 0 rp rn dref sense_amp",
        "Xsarep vdd vdd sae vdd 0 lp ln ldout sense_amp m=30",
        "Cdout dout 0 27.56f", "Cdref dref 0 27.56f",
        *ref_inputs(vdd),
    ]
    vectors = " ".join(f"v({s})" for s in SIGNALS)
    lines += [
        ".control", "set wr_singlescale", "set wr_vecnames", "set numdgt=7", f"save {vectors}",
        f"tran 10p {10 * len(CYCLES)}n 0 20p", f"wrdata waves.dat {vectors}", "quit", ".endc", ".end",
    ]
    return "\n".join(lines) + "\n"


def read_waves(path):
    with path.open() as src:
        header = src.readline().split()[1:]
        if header != [f"v({s})" for s in SIGNALS]:
            raise ValueError(f"{path}: unexpected waveform columns")
        rows = [tuple(map(float, line.split())) for line in src]
    if not rows or any(len(r) != len(SIGNALS) + 1 or not all(map(math.isfinite, r)) for r in rows):
        raise ValueError(f"{path}: empty, ragged or nonfinite waveform")
    times, *columns = zip(*rows, strict=True)
    if (times[0] != 0 or not math.isclose(times[-1], 10 * len(CYCLES) * NS, rel_tol=1e-9)
            or any(b <= a for a, b in pairwise(times))):
        raise ValueError(f"{path}: incomplete or unordered transient")
    return times, dict(zip(SIGNALS, columns, strict=True))


def grade(times, v, vdd):
    """Grade one corner. Returns measurements and a list of named failures."""
    ns = [t / NS for t in times]
    fails = []

    def fail(check, cycle, detail):
        fails.append({"check": check, "cycle": cycle, "detail": detail})

    def edges(node, fraction, direction, cycle):
        start = 10 * cycle + CLK_RISE_NS
        return [t / NS for t in crossings(zip(times, v[node]), fraction * vdd, direction,
                                          start * NS, (start + 10) * NS)]

    def at(node, t):
        for i in range(1, len(ns)):
            if ns[i] >= t:
                f = (t - ns[i - 1]) / (ns[i] - ns[i - 1])
                return v[node][i - 1] + f * (v[node][i] - v[node][i - 1])
        return v[node][-1]

    # Non-overlap, over every sample of the whole run. Thresholds are early for
    # "word line on" (10 %) and late for "precharge off" (80 %).
    pre_on = [x < 0.8 * vdd for x in v["pre_b"]]
    wl_on = [max(a, b) > 0.1 * vdd for a, b in zip(v["near0"], v["far0"])]
    for check, other in (("precharge_wordline_overlap", wl_on),
                         ("precharge_write_overlap", [x > 0.2 * vdd for x in v["wr"]])):
        hits = [t for t, p, o in zip(ns, pre_on, other) if p and o]
        if hits:
            fail(check, max(0, int((hits[0] - CLK_RISE_NS) // 10)), f"from {hits[0]:.3f} ns, {len(hits)} samples")
    glitch = max(v["wlother"])
    if glitch >= 0.2 * vdd:
        fail("unselected_wordline", None, f"peak {glitch:.3f} V")

    cycles = []
    for cycle, (kind, data) in enumerate(CYCLES):
        t0 = 10 * cycle + CLK_RISE_NS
        clk = t0 + RAMP_NS / 2
        row = {"cycle": cycle, "kind": kind, "data": data}
        cycles.append(row)
        expected = {"en": kind != "idle", "far0": kind != "idle",
                    "sae": kind == "read", "wr": kind == "write"}
        pulses = {}
        for node, wanted in expected.items():
            up, down = edges(node, 0.5, "rising", cycle), edges(node, 0.5, "falling", cycle)
            if wanted and len(up) == 1 and len(down) == 1 and up[0] < down[0]:
                pulses[node] = (up[0], down[0])
            elif wanted or up or down:
                fail(f"{node}_pulse", cycle, f"{kind}: rises {len(up)}, falls {len(down)}")
        if kind == "idle":
            continue
        # Bitlines must have recovered when this access releases precharge.
        release = edges("pre_b", 0.5, "rising", cycle)
        if len(release) != 1:
            fail("precharge_release", cycle, f"{len(release)} release edges")
        else:
            lines = [at(n, release[0]) for n in ("bl0", "blb0", "bl1", "blb1")]
            # A band about VDD: a line lifted above it has not met it either.
            row["recovery_error_v"] = max(abs(vdd - x) for x in lines)
            if row["recovery_error_v"] > 0.020 or max(abs(lines[0] - lines[1]), abs(lines[2] - lines[3])) > 0.010:
                fail("bitline_recovery", cycle, f"worst line {row['recovery_error_v'] * 1000:.1f} mV from VDD, "
                     f"pair split {max(abs(lines[0] - lines[1]), abs(lines[2] - lines[3])) * 1000:.1f} mV")
        if "far0" not in pulses or "en" not in pulses:
            continue
        up, down = pulses["far0"]
        row.update(clk_to_en_ns=pulses["en"][0] - clk, en_to_wl_ns=up - pulses["en"][0],
                   wl_width_ns=down - up)
        if down - up < MIN_WIDTH_NS:
            fail("wordline_width", cycle, f"{down - up:.3f} ns")
        end = t0 + 10
        # Gaps between interpolated threshold crossings, taking whichever
        # word-line end turns on first and off last.
        wl_first = min((t for n in ("near0", "far0") for t in edges(n, 0.1, "rising", cycle)), default=None)
        wl_last = max((t for n in ("near0", "far0") for t in edges(n, 0.1, "falling", cycle)), default=None)
        if wl_first is None or wl_last is None:
            missing = "rising" if wl_first is None else "falling"
            fail("wordline_edges", cycle, f"missing 10 % {missing} crossing at both ends")
        else:
            # Use the crossings in this access window even when their order
            # yields a negative gap. Extra crossings can only reduce a gap.
            released = edges("pre_b", 0.8, "rising", cycle)
            asserted = edges("pre_b", 0.8, "falling", cycle)
            row["gap_release_ns"] = wl_first - released[-1] if released else None
            row["gap_assert_ns"] = asserted[0] - wl_last if asserted else None
            # The access is closed (word line, sense and write off, precharge back)
            # before the next clock ramp can move the registered inputs.
            after = [t for t, p, o in zip(ns, pre_on, wl_on) if p and not o and wl_last < t < end]
            if not after:
                fail("cycle_time", cycle, "precharge did not return before the next clock edge")
            else:
                busy = [t for node in ("sae", "wr") for t, x in zip(ns, v[node])
                        if x > 0.2 * vdd and t0 <= t < end]
                row["cycle_slack_ns"] = end - max([after[0], *busy])
        if kind == "write":
            row["cell_at_wl_fall_v"] = at("cq", down)
            good = (lambda x: x > 0.9 * vdd) if data else (lambda x: x < 0.1 * vdd)
            if not good(at("cq", down)) or not good(at("cq", end)):
                fail("write", cycle, f"cell {at('cq', down):.3f} V at word-line fall")
            continue
        sign = 1 if data else -1
        diff = [sign * (a - b) for a, b in zip(v["io"], v["iob"])]
        if "sae" not in pulses:
            continue
        sae = pulses["sae"][0]
        row["diff_at_sae_v"] = at("io", sae) - at("iob", sae)
        if sign * row["diff_at_sae_v"] < MIN_DIFF_V:
            fail("sense_differential", cycle, f"{row['diff_at_sae_v'] * 1000:+.1f} mV at sense enable")
        develop = [t / NS for t in crossings(zip(times, diff), MIN_DIFF_V, "rising", up * NS, end * NS)]
        if develop:
            row.update(wl_to_diff_ns=develop[0] - up, diff_to_sae_ns=sae - develop[0])
        else:
            fail("bitline_develop", cycle, "differential never reached 100 mV")
        row["clk_to_sae_ns"] = sae - clk
        wanted = data * vdd
        if abs(at("dout", end) - wanted) > 0.1 * vdd:
            fail("read_data", cycle, f"DOUT {at('dout', end):.3f} V, expected {wanted:g}")
        if abs(at("dref", end) - wanted) > 0.1 * vdd:
            fail("reserve_read_data", cycle, f"DOUT {at('dref', end):.3f} V, expected {wanted:g}")
        if cycle == 1:
            continue  # first read: the output latches have no defined old value
        direction = "rising" if data else "falling"
        for node, key in (("dout", "sae_to_dout_ns"), ("dref", "sae_to_dref_ns")):
            hit = edges(node, 0.5, direction, cycle)
            if len(hit) == 1 and hit[0] > sae:
                row[key] = hit[0] - sae
            else:
                fail("dout_transition", cycle, f"{node}: {len(hit)} {direction} edges")

    access = [c for c in cycles if c["kind"] != "idle"]
    reads = [c for c in access if c["kind"] == "read"]
    summary = {"wlother_peak_v": glitch}
    recovery = [r["recovery_error_v"] for r in access if "recovery_error_v" in r]
    summary["max_recovery_error_v"] = max(recovery) if recovery else None

    def over(rows, key, pick):
        values = [r[key] for r in rows if r.get(key) is not None]
        return pick(values) if values else None

    summary.update(
        min_wl_width_ns=over(access, "wl_width_ns", min),
        min_gap_release_ns=over(access, "gap_release_ns", min),
        min_gap_assert_ns=over(access, "gap_assert_ns", min),
        min_cycle_slack_ns=over(access, "cycle_slack_ns", min),
        min_diff_v=min((abs(r["diff_at_sae_v"]) for r in reads if "diff_at_sae_v" in r), default=None),
    )
    # Clock-to-data: the slowest read's CLK-to-SAE, as its measured blocks,
    # plus the slowest sense-amplifier decision seen at this corner.
    sense = [r[k] for r in reads for k in ("sae_to_dout_ns", "sae_to_dref_ns") if k in r]
    timed = [r for r in reads if "wl_to_diff_ns" in r]
    if sense and timed:
        slow = max(timed, key=lambda r: r["clk_to_sae_ns"])
        terms = {k: slow[k] for k in ("clk_to_en_ns", "en_to_wl_ns", "wl_to_diff_ns", "diff_to_sae_ns")}
        terms["sae_to_dout_ns"] = max(sense)
        total = sum(terms.values())
        summary.update(terms=terms, clk_to_data_ns=total, margin_ns=ACCESS_LIMIT_NS - total,
                       column_clk_to_dout_ns=max((r["clk_to_sae_ns"] + r["sae_to_dout_ns"]
                                                  for r in reads if "sae_to_dout_ns" in r), default=None))
        if total > ACCESS_LIMIT_NS:
            fail("access_time", slow["cycle"], f"{total:.3f} ns")
    else:
        fail("access_time", None, "a clock-to-data term is missing")
    return {"cycles": cycles, "summary": summary, "failures": fails, "pass": not fails}
