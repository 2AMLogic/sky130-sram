"""Sizing exploration: a few seeded draws per candidate sizing, slow point.

Not signoff evidence (too few draws to grade); it chooses the sizing that the
full campaign then measures.

    python3 -m sim.sense_amp.explore build DIR
    klt sim DIR/request.json --wait-for-capacity 600 -o DIR/out --report-out DIR/report.json
    python3 -m sim.sense_amp.explore report DIR
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

SIM_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SIM_DIR))

from sense_amp import analyze, bench, run  # noqa: E402

DRAWS = 40
#: The first-drawn sizing the variants are deltas from.
BASE_NETLIST = Path(__file__).resolve().parent / "records" / "sizing-exploration" / "sense_amp.v0.spice"
GROUPS = {"tail": ("MTAIL",), "input": ("MINP", "MINN"), "ncross": ("MNC1", "MNC2"),
          "pcross": ("MPC1", "MPC2"), "pre": ("MPRE1", "MPRE2", "MPRE3", "MPRE4")}

#: name -> {device group: (W um, L um)}; unlisted devices keep the netlist size.
#: ``v0`` is the first-drawn sizing (tail 4, input 4, cross 2/1, precharge 1).
VARIANTS = {
    "v1": {"tail": (2, 0.15)},
    "v2": {"input": (8, 0.3), "ncross": (4, 0.15), "pcross": (2, 0.15)},
    "v3": {"input": (8, 0.3), "ncross": (4, 0.3), "pcross": (2, 0.3)},
    "v4": {"tail": (8, 0.15), "input": (16, 0.15), "ncross": (8, 0.15),
           "pcross": (4, 0.15), "pre": (2, 0.15)},
    "v5": {"tail": (8, 0.15), "input": (16, 0.3), "ncross": (8, 0.15),
           "pcross": (4, 0.15), "pre": (2, 0.15)},
    "v6": {"tail": (2, 0.15), "input": (8, 0.15), "ncross": (8, 0.15), "pcross": (2, 0.15),
           "pre": (2, 0.15)},
}


def resize(netlist: str, sizes: dict[str, tuple[float, float]]) -> str:
    widths = {name: w for group, (w, _) in sizes.items() for name in GROUPS[group]}
    lengths = {name: length for group, (_, length) in sizes.items() for name in GROUPS[group]}
    lines = bench.dut(netlist, widths).splitlines()
    for i, line in enumerate(lines):
        name = line.split()[0][1:] if line.startswith("X") else None
        if name in lengths:
            lines[i] = re.sub(r"(?<=\s)L=\S+", f"L={lengths[name]:g}", line)
    return "\n".join(lines) + "\n"


def build(out: Path) -> None:
    (out / "decks").mkdir(parents=True, exist_ok=True)
    netlist = BASE_NETLIST.read_text()
    section, temp_c, vdd = run.POINTS["slow"]
    plan = run.plan("slow", DRAWS)
    decks = []
    for name, sizes in VARIANTS.items():
        for i in range(DRAWS):
            unit = f"{name}-{i:03d}"
            (out / "decks" / f"{unit}.spice").write_text(bench.compose(
                resize(netlist, sizes), model_lib=run.MODEL_LIB, section=section,
                temp_c=temp_c, vdd=vdd, seed=plan.seed(i)))
            decks.append({"id": unit, "deck": f"decks/{unit}.spice", "timeout_s": 600})
    (out / "request.json").write_text(json.dumps({
        "backend": "batch", "models": {"pdk": "sky130A"}, "decks": decks,
        "options": {"max_workers": 8},
        "batch": {"job_timeout_s": 3500, "poll_timeout_s": 4200}}, indent=1) + "\n")


def report(directory: Path) -> None:
    _, _, vdd = run.POINTS["slow"]
    rows = {}
    for name in VARIANTS:
        draws = []
        for i in range(DRAWS):
            log = directory / "out" / f"{name}-{i:03d}" / "stdout.bin"
            text = log.read_text(errors="replace") if log.is_file() else ""
            draws.append({"index": i, **bench.parse(text, vdd)})
        group = analyze.reduce_group(draws, vdd)
        group.pop("values")
        rows[name] = {"sizes": VARIANTS[name], **group}
    print(json.dumps(rows, indent=1))


if __name__ == "__main__":
    {"build": build, "report": report}[sys.argv[1]](Path(sys.argv[2]))
