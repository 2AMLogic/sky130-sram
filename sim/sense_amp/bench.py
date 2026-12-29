"""Sense-amplifier offset and decision bench: deck composition and log parsing.

One deck is one mismatch draw at one PVT point, run by one ngspice process.
The ``.control`` script alters only DC sources between transients -- never
``reset`` -- so the circuit, and with it every AGAUSS mismatch term, is parsed
once and held for the whole differential sweep. The deck proves it per draw:
it prints each input device's threshold before and after the sweep and re-runs
the two final bracket points (0.1 mV apart) at the end.

The bitlines float while the amplifier is enabled, so the source setting is not
the differential the amplifier sees. The bracket replays and the decision checks
record ``V(BL) - V(BLB)`` at the 50 % point of sense enable, and the overdrive
limit is applied to those values. Every transient's results are cleared to
``UNMEASURED`` first, so a failed ``meas`` cannot leave the previous run's value.

Sign convention: ``d = V(BL) - V(BLB)``; ``d > 0`` reads ``DOUT = 1``.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

#: Bench assumptions, all recorded with the results.
C_BITLINE_F = 65e-15
C_DOUT_F = 27.56e-15
R_SWITCH_OHM = 1000.0
SAE_EDGE_S = 0.1e-9
D_SWEEP_V = 0.4          # threshold search and preload differential, +/-
BISECTIONS = 13          # bracket width 0.8 V / 2**13 = 0.098 mV
OVERDRIVE_V = 0.010       # limit on the overdrive at BL/BLB
OVERDRIVE_DRIVE_V = 0.0095  # source step beyond the bracket; margin for loading
T_STOP = 8.0e-9
T_SAE_TEST = 5.0e-9      # start of the sense-enable edge of the measured cycle
T_SAMPLE = 7.9e-9        # decisions are read here, 2.85 ns after SAE 50 %

UNMEASURED = 99.0         # no voltage or decision time can take this value
INPUT_DEVICES = ("minp", "minn")
NETLIST = Path(__file__).resolve().parents[2] / "design" / "netlist" / "sense_amp.spice"


def dut(netlist_text: str, widths: dict[str, float] | None = None) -> str:
    """The derived netlist, optionally with instance widths replaced (the
    negative control). Junction area and perimeter scale with the width."""
    lines: list[str] = []
    for line in netlist_text.splitlines():          # join '+' continuations
        if line.startswith("+") and lines:
            lines[-1] += " " + line[1:].strip()
        else:
            lines.append(line)
    pending = {k.lower(): v for k, v in (widths or {}).items()}
    for i, line in enumerate(lines):
        if not line.startswith("X"):
            continue
        name = line.split()[0][1:].lower()
        if name not in pending:
            continue
        w = pending.pop(name)
        for key, value in (("W", w), ("ad", 0.29 * w), ("as", 0.29 * w),
                           ("pd", 2 * (w + 0.29)), ("ps", 2 * (w + 0.29)),
                           ("nrd", 0.29 / w), ("nrs", 0.29 / w)):
            lines[i], n = re.subn(rf"(?<=\s){key}=\S+", f"{key}={value:.6g}", lines[i])
            if n != 1:
                raise ValueError(f"{name}: expected one {key}= on the instance line")
    if pending:
        raise ValueError(f"no instance(s) {sorted(pending)} in the netlist")
    return "\n".join(lines) + "\n"


def _vth(device: str) -> str:
    return f"@m.xsa.x{device}.msky130_fd_pr__nfet_01v8[vth]"


def _run(dpre: str, dtst: str) -> list[str]:
    return [
        "destroy all",
        *(f"let const.{v} = {UNMEASURED:g}" for v in ("diff", "qp", "qe", "vin")),
        f"alter vdpre = {dpre}",
        f"alter vdtst = {dtst}",
        f"tran 5p {T_STOP:g}",
        f"meas tran vp find v(outp) at={T_SAMPLE:g}",
        f"meas tran vn find v(outn) at={T_SAMPLE:g}",
        "let const.diff = vp - vn",
        f"meas tran qpre find v(dout) at={T_SAE_TEST - 0.1e-9:g}",
        f"meas tran qend find v(dout) at={T_SAMPLE:g}",
        "let const.qp = qpre",
        "let const.qe = qend",
        f"meas tran vbl find v(bl) at={T_SAE_TEST + SAE_EDGE_S / 2:g}",
        f"meas tran vblb find v(blb) at={T_SAE_TEST + SAE_EDGE_S / 2:g}",
        "let const.vin = vbl - vblb",
    ]


def seal(deck: str) -> str:
    """Make the deck print its own digest, so a log can be bound to it."""
    digest = hashlib.sha256(deck.encode()).hexdigest()
    return deck.replace(".control\n", f'.control\necho "DECK {digest}"\n', 1)


def ran_this_deck(deck: str, log: str) -> bool:
    """True if ``deck`` is intact and ``log`` came from executing it."""
    m = re.search(r'^echo "DECK ([0-9a-f]{64})"\n', deck, re.M)
    if not m or seal(deck[:m.start()] + deck[m.end():]) != deck:
        return False
    return [f[1:] for f in map(str.split, log.splitlines()) if f[:1] == ["DECK"]] == [[m[1]]]


def compose(netlist_text: str, *, model_lib: str, section: str, temp_c: float,
            vdd: float, seed: int, widths: dict[str, float] | None = None) -> str:
    """The deck of one draw. ``model_lib`` is the path the executing host reads."""
    mid_v = vdd / 2.0
    e = SAE_EDGE_S
    s = D_SWEEP_V
    lines = [
        f"* sense_amp offset draw: {section} {temp_c:g}C {vdd:g}V seed {seed}",
        f'.lib "{model_lib}" {section}',
        f".temp {temp_c:g}",
        f".options seed={seed}",
        dut(netlist_text, widths).rstrip(),
        f"Vdd vdd 0 {vdd:g}",
        f"Xsa bl blb sae vdd 0 outp outn dout sense_amp",
        "* differential: preload value until 3.7 ns, then the value under test.",
        "* Read common mode: the high bitline stays at VDD, the other drops by |d|.",
        "Vdpre dpre 0 0",
        "Vdtst dtst 0 0",
        "Vsel sel 0 PWL(0 0 3.7n 0 3.71n 1)",
        "Bd d 0 V = v(dpre) + (v(dtst) - v(dpre)) * v(sel)",
        "Bbl bls 0 V = v(vdd) - max(-v(d), 0)",
        "Bblb blbs 0 V = v(vdd) - max(v(d), 0)",
        "* bitlines float on their capacitance while the amplifier is enabled",
        "Vcon con 0 PWL(0 1 0.40n 1 0.41n 0 3.70n 0 3.71n 1 4.90n 1 4.91n 0)",
        "Sbl bls bl con 0 swm",
        "Sblb blbs blb con 0 swm",
        f".model swm sw vt=0.5 vh=0 ron={R_SWITCH_OHM:g} roff=1e12",
        f"Cbl bl 0 {C_BITLINE_F:g}",
        f"Cblb blb 0 {C_BITLINE_F:g}",
        f"Cdout dout 0 {C_DOUT_F:g}",
        f"Vsae sae 0 PWL(0 0 0.5n 0 {0.5e-9 + e:g} {vdd:g} 3.5n {vdd:g} "
        f"{3.5e-9 + e:g} 0 {T_SAE_TEST:g} 0 {T_SAE_TEST + e:g} {vdd:g})",
        ".control",
        "set noaskquit",
        "set num_threads=1",    # OpenMP spinning costs 100x on a loaded host
        "set numdgt=10",
        "let diff = 0",
        "let qp = 0",
        "let qe = 0",
        "let vin = 0",
        f"let lo = {-s:g}",
        f"let hi = {s:g}",
        "let mid = 0",
        "let k = 0",
        "let d = 0",
        f"alter vdpre = {-s:g}",
        f"alter vdtst = {-s:g}",
        "op",
    ]
    for dev in INPUT_DEVICES:
        lines.append(f"let const.{dev}a = {_vth(dev)}")
    lines += _run(f"{-s:g}", f"{-s:g}")
    lines += ['echo "SWEEP $&const.lo $&const.diff"']
    lines += _run(f"{-s:g}", f"{s:g}")
    lines += ['echo "SWEEP $&const.hi $&const.diff"',
              f"dowhile const.k < {BISECTIONS}",
              "  let const.mid = (const.lo + const.hi) / 2"]
    lines += ["  " + c for c in _run(f"{-s:g}", "$&const.mid")]
    lines += ['  echo "SWEEP $&const.mid $&const.diff"',
              "  if const.diff > 0",
              "    let const.hi = const.mid",
              "  else",
              "    let const.lo = const.mid",
              "  end",
              "  let const.k = const.k + 1",
              "end",
              'echo "BRACKET $&const.lo $&const.hi"']
    # Decision check: opposite preload, then just under 10 mV beyond the bracket.
    for pol, dexpr, preload, edge in (
        ("pos", f"const.lo + {OVERDRIVE_DRIVE_V:g}", -s, "rise"),
        ("neg", f"const.hi - {OVERDRIVE_DRIVE_V:g}", s, "fall"),
    ):
        lines.append(f"let const.d = {dexpr}")
        lines += _run(f"{preload:g}", "$&const.d")
        lines += [
            "let const.tdec = -1",
            f"meas tran tsae when v(sae)={mid_v:g} rise=2",
            f"meas tran tout when v(dout)={mid_v:g} {edge}=1 td={T_SAE_TEST:g}",
            "let const.tdec = tout - tsae",
            f'echo "CHECK {pol} $&const.d $&const.qp $&const.qe $&const.diff $&const.tdec $&const.vin"',
        ]
    # Same draw after the whole sweep: the two bracket points, 0.1 mV apart,
    # must still decide opposite ways.
    for end in ("lo", "hi"):
        lines += _run(f"{-s:g}", f"$&const.{end}")
        lines.append(f'echo "REPEAT {end} $&const.diff $&const.vin"')
    lines += ["destroy all", f"alter vdpre = {-s:g}", f"alter vdtst = {-s:g}", "op"]
    for dev in INPUT_DEVICES:
        lines.append(f"let const.{dev}b = {_vth(dev)}")
        lines.append(f'echo "VTH {dev} $&const.{dev}a $&const.{dev}b"')
    lines += ['echo "DONE"', "quit 0", ".endc", ".end"]
    return seal("\n".join(lines) + "\n")


def parse(log: str, vdd: float) -> dict:
    """Reduce one draw's log. ``ok`` is False, with ``reason``, for a draw that
    produced no resolved threshold -- such a draw is counted, never dropped."""
    sweep: list[tuple[float, float]] = []
    checks: dict[str, dict] = {}
    vth: dict[str, tuple[float, float]] = {}
    bracket = None
    repeat: dict[str, float] = {}
    pin: dict[str, float] = {}           # bracket end -> V(BL) - V(BLB)
    unmeasured = False
    done = False
    for line in log.splitlines():
        f = line.split()
        if not f:
            continue
        if f[0] == "SWEEP":
            sweep.append((float(f[1]), float(f[2])))
            unmeasured |= sweep[-1][1] == UNMEASURED
        elif f[0] == "BRACKET":
            bracket = (float(f[1]), float(f[2]))
        elif f[0] == "CHECK":
            d, qpre, qend, diff, tdec, vin = map(float, f[2:8])
            unmeasured |= UNMEASURED in (qpre, qend, diff, vin)
            positive = f[1] == "pos"
            started = qpre < 0.1 * vdd if positive else qpre > 0.9 * vdd
            landed = qend > 0.9 * vdd if positive else qend < 0.1 * vdd
            checks[f[1]] = {"d_v": d, "pin_v": vin, "decision_s": tdec,
                            "ok": started and landed and tdec > 0}
        elif f[0] == "REPEAT":
            repeat[f[1]], pin[f[1]] = float(f[2]), float(f[3])
            unmeasured |= UNMEASURED in (repeat[f[1]], pin[f[1]])
        elif f[0] == "VTH":
            vth[f[1]] = (float(f[2]), float(f[3]))
        elif f[0] == "DONE":
            done = True
    out = {"ok": False, "sweep": sweep, "bracket": bracket, "checks": checks,
           "vth": vth, "repeat": repeat, "bracket_pin_v": pin}
    # Overdrive at the pins against every threshold inside the bracket: it must
    # be positive and at most OVERDRIVE_V, else the decision check is void.
    if set(pin) == {"lo", "hi"}:
        for pol, check in checks.items():
            sign = 1 if pol == "pos" else -1
            span = sorted(sign * (check["pin_v"] - pin[end]) for end in ("lo", "hi"))
            check["overdrive_v"] = span
            check["ok"] = check["ok"] and 0 < span[0] and span[1] <= OVERDRIVE_V
    if not done or bracket is None or len(sweep) != BISECTIONS + 2:
        out["reason"] = "incomplete log"
    elif unmeasured:
        out["reason"] = "failed measurement"
    elif not (sweep[0][1] < -0.9 * vdd and sweep[1][1] > 0.9 * vdd):
        out["reason"] = "threshold outside the swept range or unresolved end point"
    elif (set(repeat) != {"lo", "hi"} or not repeat["lo"] < 0 < repeat["hi"]
          or any(a != b for a, b in vth.values())):
        out["reason"] = "mismatch changed within the draw"
    elif len(vth) != len(INPUT_DEVICES) or set(checks) != {"pos", "neg"}:
        out["reason"] = "missing check"
    else:
        out["ok"] = True
    return out
