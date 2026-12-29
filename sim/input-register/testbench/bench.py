"""Deck generator and grader for the input-register bench (issue #34).

One self-contained ngspice deck per PVT point. Each deck runs, in one ngspice
process, the whole 10 ps bisection for setup, hold and the two minimum clock
pulse widths; the verdict of every trial is printed, so the search is
reproducible from the retained log. See ../README.md for the definitions.
"""

from __future__ import annotations

import re

# --- stimulus and criterion (all times in ns unless named otherwise) ---------
RAMP = 0.47            # condition A: linear rail-to-rail ramp of D and CLK
STEP = 0.010           # search grid
TRAN_STEP_PS = 2       # transient step, as DR-0001's reference register
Q_LOAD_FF = 27.56      # lumped load on the observed Q (assumption)
CLOCK_REPLICAS = 45    # other registers on the internal clock net
RAIL_BAND = 0.10       # Q within 10 % of the correct rail
CLKQ_LIMIT = 1.10      # clock-to-Q limit, times the reference value
REF_SEP = 2.0          # setup separation of the reference run
SETUP_TARGET = 0.50
HOLD_TARGET = 0.10

# Search ranges in grid steps: (known-failing end, known-passing end)
RANGES = {"setup": (-50, 100), "hold": (-80, 80),
          "pw_high": (1, 150), "pw_low": (1, 150)}
CONSTRAINTS = tuple(RANGES)
DIRECTIONS = ("rise", "fall")  # direction of D (and of Q) at the graded edge
MONO_PROBES = (5,)             # extra steps either side of each boundary

HALF = RAMP / 2


def _ns(x: float) -> str:
    return f"{x:.6f}n"


def _pwl(points) -> str:
    """``points`` are (time, value) where each item is a literal or ``$&var``."""
    return " ".join(f"{t} {v}" for t, v in points)


def _trial(constraint: str, direction: str, vdd: float) -> list[str]:
    """Nutmeg lines running one trial at offset/width ``const.k`` grid steps.

    Sets ``const.ok`` (1 pass, 0 fail) and ``const.cq`` (clock-to-Q in s, or -1).
    """
    new, old = (vdd, 0.0) if direction == "rise" else (0.0, vdd)
    half = vdd / 2
    x = f"let const.x = const.k * {STEP * 1e-9!r}"
    lines = [x]

    def var(name: str, expr: str) -> str:
        lines.append(f"let const.{name} = {expr}")
        return f"$&const.{name}"

    def ramp(mid: float, a: float, b: float):
        return [(_ns(mid - HALF), a), (_ns(mid + HALF), b)]

    clk_base = [("0", 0), *ramp(3, 0, vdd), *ramp(8, vdd, 0)]
    edge = f"{13e-9!r}"           # graded rising CLK midpoint, seconds
    stop = 16.0

    if constraint in ("setup", "hold"):
        clk = clk_base + ramp(13, 0, vdd) + [(_ns(stop), vdd)]
        if constraint == "setup":
            t0 = var("t0", f"{13e-9!r} - const.x - {HALF * 1e-9!r}")
            t1 = var("t1", f"{13e-9!r} - const.x + {HALF * 1e-9!r}")
            data = [("0", old), (t0, old), (t1, new), (_ns(stop + 2), new)]
        else:
            t0 = var("t0", f"{13e-9!r} + const.x - {HALF * 1e-9!r}")
            t1 = var("t1", f"{13e-9!r} + const.x + {HALF * 1e-9!r}")
            data = [("0", old), *ramp(10, old, new), (t0, new), (t1, old),
                    (_ns(stop + 2), old)]
        tran_stop = _ns(stop)
        pre_t, end_t = 12.0e-9, 15.9e-9
        td = 11.5e-9
    else:
        high = constraint == "pw_high"
        # pulse of 50 % width x: leading edge midpoint at `lead`
        lead = 13.0 if high else 8.0
        base, top = (0.0, vdd) if high else (vdd, 0.0)
        wide = ["if const.k > 47"]
        a = [f"let const.p1 = {(lead + HALF) * 1e-9!r}",
             f"let const.p2 = {(lead - HALF) * 1e-9!r} + const.x",
             f"let const.p3 = {(lead + HALF) * 1e-9!r} + const.x",
             f"let const.vp = {top!r}",
             f"let const.vp2 = {top!r}"]
        # runt pulse: same slope, turns back before the opposite rail
        # (1 ps flat top: two PWL points may not share a time)
        b = [f"let const.p1 = {lead * 1e-9 - 0.5e-12!r} + const.x / 2",
             f"let const.p2 = const.p1 + {1e-12!r}",
             f"let const.p3 = {(lead + HALF) * 1e-9!r} + const.x",
             f"let const.vp = {base!r} + ({top!r} - {base!r}) * "
             f"(0.5 + const.x / {2 * RAMP * 1e-9!r})",
             "let const.vp2 = const.vp"]
        lines += wide + a + ["else"] + b + ["end"]
        pulse = [(_ns(lead - HALF), base), ("$&const.p1", "$&const.vp"),
                 ("$&const.p2", "$&const.vp2"), ("$&const.p3", base)]
        if high:
            clk = clk_base + pulse + [(_ns(stop + 2), 0)]
            data = [("0", old), *ramp(10, old, new), (_ns(stop + 2), new)]
            tran_stop = _ns(stop)
            pre_t, end_t = 12.0e-9, 15.9e-9
            td = 11.5e-9
        else:
            # rising 3, falling 8 (the pulse's leading edge), rising 8 + x
            clk = [("0", 0), *ramp(3, 0, vdd), *pulse, (_ns(20), vdd)]
            data = [("0", old), *ramp(5.5, old, new), (_ns(20), new)]
            edge = f"({8e-9!r} + const.x)"
            var("tstop", f"{11.0e-9!r} + const.x")
            tran_stop = "$&const.tstop"
            pre_t, td = 7.5e-9, 7.5e-9
            end_t = None
            var("tend", f"{10.9e-9!r} + const.x")

    end_at = "$&const.tend" if end_t is None else repr(end_t)
    lines += [
        f"alter @vclk[pwl] = [ {_pwl(clk)} ]",
        f"alter @vd[pwl] = [ {_pwl(data)} ]",
        f"tran {TRAN_STEP_PS}p {tran_stop}",
        "let tq = -1",
        "let tci = -1",
        f"meas tran qpre find v(q) at={pre_t!r}",
        f"meas tran qend find v(q) at={end_at}",
        f"meas tran tq when v(q)={half!r} td={td!r} {direction}=1",
        f"meas tran tci when v(clki)={half!r} td={td!r} rise=1",
        "let const.cq = -1",
        "let const.ins = -1",
        "let const.ok = 0",
        "if tq > 0",
        f"let const.cq = tq - {edge}",
        "end",
        "if tci > 0",
        f"let const.ins = tci - {edge}",
        "end",
        f"if abs(qpre - {old!r}) <= {RAIL_BAND * vdd!r}",
        f"if abs(qend - {new!r}) <= {RAIL_BAND * vdd!r}",
        "if const.cq > 0",
        f"if const.cq <= {CLKQ_LIMIT!r} * const.ref",
        "let const.ok = 1",
        "end",
        "end",
        "end",
        "end",
        "destroy all",
    ]
    return lines


def _emit(constraint, direction, vdd, tag) -> list[str]:
    return _trial(constraint, direction, vdd) + [
        f"echo TRIAL {constraint} {direction} {tag} $&const.k $&const.ok $&const.cq"
    ]


def _search(constraint: str, direction: str, vdd: float) -> list[str]:
    lo, hi = RANGES[constraint]
    key = f"{constraint} {direction}"
    out = [f"echo BEGIN {key}",
           f"let const.k = {lo}", *_emit(constraint, direction, vdd, "end_lo"),
           "let const.oklo = const.ok",
           f"let const.k = {hi}", *_emit(constraint, direction, vdd, "end_hi"),
           "if const.oklo = 0 & const.ok = 1",
           f"let const.lo = {lo}",
           f"let const.hi = {hi}",
           "while const.hi - const.lo > 1",
           "let const.k = floor((const.lo + const.hi) / 2)",
           *_emit(constraint, direction, vdd, "bisect"),
           "if const.ok = 1",
           "let const.hi = const.k",
           "else",
           "let const.lo = const.k",
           "end",
           "end",
           # negative control: one grid step into the failing region, and the
           # adjacent passing point, each re-run from scratch
           "let const.k = const.lo",
           *_emit(constraint, direction, vdd, "control_fail"),
           "let const.k = const.hi",
           *_emit(constraint, direction, vdd, "control_pass")]
    for n in MONO_PROBES:
        for side, sign, tag in (("lo", "-", "mono_fail"), ("hi", "+", "mono_pass")):
            limit = lo if side == "lo" else hi
            cmp_ = ">=" if side == "lo" else "<="
            out += [f"let const.k = const.{side} {sign} {n}",
                    f"if const.k {cmp_} {limit}",
                    *_emit(constraint, direction, vdd, tag),
                    "end"]
    out += [f"echo BRACKET {key} $&const.lo $&const.hi",
            "else",
            f"echo OPEN {key} unbracketed oklo $&const.oklo okhi $&const.ok",
            "end"]
    return out


def compose_deck(corner_id: str, sections, lib_ref: str, netlist_name: str,
                 vdd: float, temp: float, replicas_explicit: bool = False) -> str:
    """The complete deck for one PVT point.

    ``replicas_explicit`` instantiates every replica register separately
    instead of one ``m=45`` instance; it is used once, to check the lumped
    load model, not for the characterization.
    """
    lines = [f"* input-register bench @ {corner_id} -- generated by bench.py",
             f"* temp={temp} C vdd={vdd} V"]
    lines += [f'.lib "{lib_ref}" {s}' for s in sections]
    lines += [f".temp {temp!r}", f'.include "{netlist_name}"',
              f"Vdd vpwr 0 {vdd!r}",
              "Vclk clk 0 PWL(0 0 1n 0)",
              "Vd d 0 PWL(0 0 1n 0)",
              "Xbuf clk clki vpwr 0 clock_buffer",
              "Xdut d clki q vpwr 0 input_register",
              f"Cq q 0 {Q_LOAD_FF}f"]
    if replicas_explicit:
        lines += [f"Xrep{i} 0 clki qr{i} vpwr 0 input_register"
                  for i in range(CLOCK_REPLICAS)]
    else:
        lines.append(f"Xrep 0 clki qr vpwr 0 input_register m={CLOCK_REPLICAS}")
    lines += [".control", "set num_threads=1", "set numdgt=10", "set noaskquit",
              "let const.k = 0", "let const.x = 0", "let const.ok = 0",
              "let const.cq = 0", "let const.ins = 0", "let const.ref = 1",
              "let const.lo = 0", "let const.hi = 0", "let const.oklo = 0",
              "let const.t0 = 0", "let const.t1 = 0", "let const.p1 = 0",
              "let const.p2 = 0", "let const.p3 = 0", "let const.vp = 0",
              "let const.vp2 = 0", "let const.tstop = 0", "let const.tend = 0",
              "save v(q) v(clki) v(clk) v(d)"]
    refs = {}
    for direction in DIRECTIONS:
        lines += [f"let const.ref = 1", f"let const.k = {round(REF_SEP / STEP)}",
                  *_trial("setup", direction, vdd),
                  f"let const.ref_{direction} = const.cq",
                  f"echo REF {direction} $&const.cq $&const.ins"]
        refs[direction] = f"const.ref_{direction}"
    for constraint in CONSTRAINTS:
        for direction in DIRECTIONS:
            lines += [f"let const.ref = {refs[direction]}",
                      *_search(constraint, direction, vdd)]
    lines += ["echo DONE", ".endc", ".end", ""]
    return "\n".join(lines)


def parse_log(text: str) -> dict:
    """Parse one unit's stdout into refs, trials, brackets and open results."""
    res = {"ref": {}, "brackets": {}, "open": [], "trials": [], "done": False}
    # ngspice's progress meter has no newline, so it can prefix an echo line
    text = re.sub(r"Reference value :\s+[-+0-9.eE]+", "\n", text)
    for line in text.splitlines():
        f = line.split()
        if not f:
            continue
        if f[0] == "REF" and len(f) == 4:
            res["ref"][f[1]] = {"clk_q_s": float(f[2]), "insertion_s": float(f[3])}
        elif f[0] == "TRIAL" and len(f) == 7:
            res["trials"].append({
                "constraint": f[1], "direction": f[2], "tag": f[3],
                "k": int(round(float(f[4]))), "ok": bool(round(float(f[5]))),
                "clk_q_s": float(f[6])})
        elif f[0] == "BRACKET" and len(f) == 5:
            res["brackets"][f"{f[1]} {f[2]}"] = (
                int(round(float(f[3]))), int(round(float(f[4]))))
        elif f[0] == "OPEN":
            res["open"].append(" ".join(f[1:]))
        elif f[0] == "DONE":
            res["done"] = True
    return res


def grade_point(res: dict) -> dict:
    """Per-point values, negative-control verdict and every open problem."""
    problems = list(res["open"])
    if not res["done"]:
        problems.append("deck did not reach DONE")
    for d in DIRECTIONS:
        if res["ref"].get(d, {}).get("clk_q_s", -1) <= 0:
            problems.append(f"no reference clock-to-Q for {d}")
    values, control = {}, {}
    for c in CONSTRAINTS:
        for d in DIRECTIONS:
            key = f"{c} {d}"
            if key not in res["brackets"]:
                problems.append(f"{key}: no bracket")
                continue
            lo, hi = res["brackets"][key]
            trials = [t for t in res["trials"]
                      if t["constraint"] == c and t["direction"] == d]
            tags = {t["tag"]: t for t in trials}
            fail, ok = tags.get("control_fail"), tags.get("control_pass")
            control[key] = bool(fail and ok and fail["k"] == lo and ok["k"] == hi
                                and hi - lo == 1 and not fail["ok"] and ok["ok"])
            if not control[key]:
                problems.append(f"{key}: negative control did not hold")
            bad = [t["k"] for t in trials
                   if (t["tag"] == "mono_fail" and t["ok"])
                   or (t["tag"] == "mono_pass" and not t["ok"])]
            if bad:
                problems.append(f"{key}: non-monotonic at steps {bad}")
            values[key] = {"fail_ns": round(lo * STEP, 3),
                           "pass_ns": round(hi * STEP, 3)}
    worst = {}
    for c in CONSTRAINTS:
        have = [(values[f"{c} {d}"]["pass_ns"], d) for d in DIRECTIONS
                if f"{c} {d}" in values]
        if len(have) == len(DIRECTIONS):
            value, direction = max(have)
            worst[c] = {"pass_ns": value, "direction": direction}
    return {"values": values, "worst": worst, "control": control,
            "problems": problems}
