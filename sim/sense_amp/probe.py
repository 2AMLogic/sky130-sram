"""One-device ``showmod`` probe: which mismatch terms the chosen geometries draw.

One instance of each (type, width, L = 0.15 um) in the netlist, biased on its
own, with every model parameter printed by ``showmod``. Comparing a ``<c>_mm``
deck at two seeds against the ``<c>`` section (mismatch off) names the terms
that move.
"""

from __future__ import annotations

import re

#: (label, device, width in um) -- every geometry in design/netlist/sense_amp.spice
GEOMETRIES = (
    ("n8", "nfet", 8), ("n2", "nfet", 2), ("n065", "nfet", 0.65),
    ("p3", "pfet", 3), ("p2", "pfet", 2), ("p1", "pfet", 1),
)


def compose(*, model_lib: str, section: str, seed: int) -> str:
    lines = [f"* showmod probe {section} seed {seed}", f'.lib "{model_lib}" {section}',
             ".temp 25", f".options seed={seed}", "Vdd vdd 0 1.8"]
    for label, kind, w in GEOMETRIES:
        bias = f"d{label} d{label} 0 0" if kind == "nfet" else f"d{label} d{label} vdd vdd"
        lines.append(f"X{label} {bias} sky130_fd_pr__{kind}_01v8 w={w} l=0.15")
        lines.append(f"I{label} " + (f"vdd d{label}" if kind == "nfet" else f"d{label} 0") + " 10u")
    lines += [".control", "set num_threads=1", "set width=200", "op"]
    for label, kind, _ in GEOMETRIES:
        lines.append(f"echo DEVICE {label}")
        lines.append(f"showmod m.x{label}.msky130_fd_pr__{kind}_01v8")
    lines += ['echo "DONE"', "quit 0", ".endc", ".end"]
    return "\n".join(lines) + "\n"


def parse(log: str) -> dict[str, dict[str, str]]:
    """``{geometry label: {model parameter: printed value}}``."""
    out: dict[str, dict[str, str]] = {}
    current = None
    for line in log.splitlines():
        f = line.split()
        if len(f) == 2 and f[0] == "DEVICE":
            current = out.setdefault(f[1], {})
        elif current is not None and len(f) == 2 and re.fullmatch(r"[a-z]\w*", f[0]):
            current[f[0]] = f[1]
    return out


def active_terms(off: dict, draws: list[dict]) -> dict[str, list[str]]:
    """Parameters per geometry that differ between a mismatch draw and the
    mismatch-off section, or between draws."""
    return {
        label: sorted(k for k in params if any(d[label].get(k) != params[k] for d in draws))
        for label, params in off.items()
    }
