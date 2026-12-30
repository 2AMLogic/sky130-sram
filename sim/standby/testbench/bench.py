"""Standby-leakage bench: unit circuits, deck composition, parsing and totals.

One deck holds one isolated copy of every unit circuit (a bit cell in each
state, each periphery block in each idle state) at one PVT point, solved by one
DC operating point. Every port of every unit, ground included, has its own
ideal source, except the loads the circuit really leaves open (``DOUT``, and
the whole row decoder's outputs and internal nets): those are only probed, and
their solved level is checked.

A unit's current is the sum of the current delivered by its sources held at
VDD (its supply, plus bitlines, buses and logic inputs held high). By
Kirchhoff's law that is the current the unit returns to its 0 V sources, so
each current path to ground is counted in exactly one unit. ``closure`` (the
sum over all sources of a unit) checks it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DESIGN = ROOT / "design"
NETLISTS = {
    # the cell the layout is verified against (layout/bitcell, issue #47)
    "bitcell_6t.spice": ROOT / "layout/bitcell/upstream/bitcell_6t.spice",
    "precharge.spice": DESIGN / "bitline" / "precharge.spice",
    "column_mux.spice": DESIGN / "bitline" / "column_mux.spice",
    "write_driver.spice": DESIGN / "bitline" / "write_driver.spice",
    "sense_amp.spice": DESIGN / "netlist" / "sense_amp.spice",
    "row_decoder.spice": DESIGN / "row_decoder" / "row_decoder.spice",
    "input_path.spice": DESIGN / "netlist" / "input_path.spice",
}

LIMIT_A = 5e-6
STRETCH_A = 2e-6
TYPICAL = ("tt", 25.0, 1.8)
GMIN_GRID = 1e-15
GMIN_CHECK = 1e-16
GMIN_DEFAULT = 1e-12          # ngspice's default, reported for information
GMIN_SMALL = 0.01             # largest accepted relative change of the total
# Tighter values (abstol=1e-16, reltol=1e-6) do not converge on the floating
# stack nodes: ngspice falls back to a source ramp and reports nA to uA that
# are not there. parse_log rejects that fallback.
TOLERANCES = "abstol=1e-14 reltol=1e-3"
# Some cold and typical-temperature points away from the graded one do not
# converge at TOLERANCES. Every point but the graded one is also solved with
# these, and they are used only where the first solve fails.
RELAXED_TOLERANCES = "abstol=1e-12 reltol=2e-2 vntol=1e-3"
# The whole row decoder only converges at ngspice's default gmin and abstol.
WHOLE_DECODER_TOLERANCES = "abstol=1e-12 reltol=1e-3"
DECODER_AGREE = 0.01          # gate sum against the whole decoder
STATE_BAND = 0.20             # a solved state node has not flipped
CLOSURE_REL, CLOSURE_ABS = 1e-3, 1e-12

CELLS = 8192
ADDRESSES = tuple(range(128))
MISSING = [
    "self-timed control block (design/control, #45), not measured here: "
    "generation and drivers of the word-line enable, PRE_B, SAE and WR",
    "its delay line (design/control, #45), not measured here",
]


@dataclass
class Unit:
    name: str
    subckt: str
    ports: list[tuple[str, int]]          # (port, level: 0 or 1) in subckt order
    nodes: dict[str, int] = field(default_factory=dict)  # state node -> level
    free: list[str] = field(default_factory=list)  # ports left without a source
    extra: list[str] = field(default_factory=list)  # fault devices
    solved: tuple[str, ...] = ()  # state nodes left to the solver (nodeset)
    # output port -> expected level: no source, nodeset and probed
    open: dict[str, int] = field(default_factory=dict)

    def probes(self) -> list[tuple[str, int]]:
        """``(node, level)`` of every node left to the solver."""
        return ([(f"x{self.name}.{n}", lvl)
                 for n, lvl in self.nodes.items() if n in self.solved]
                + [(self.net(p), lvl) for p, lvl in self.open.items()])

    def forced(self) -> list[tuple[str, str, int]]:
        """``(source, node, level)`` of every output and state node that an
        ideal source holds at its rail."""
        return ([(self.source(p), self.net(p), lvl)
                 for p, lvl in self.ports
                 if p in self.free and p not in self.open]
                + [(f"v_{self.name}_n_{_clean(n)}", f"x{self.name}.{n}", lvl)
                   for n, lvl in self.nodes.items() if n not in self.solved])

    def source(self, port: str) -> str:
        return f"v_{self.name}_{_clean(port)}"

    def net(self, port: str) -> str:
        return f"{self.name}_{_clean(port)}"


def _clean(port: str) -> str:
    return re.sub(r"\W", "", port).lower()


def probe_node(node: str) -> str:
    """The name a node is printed under. ngspice reads ``v(a[0])`` as a vector
    index, so a bracketed node is printed through a unity-gain copy."""
    return "probe_" + re.sub(r"\W", "_", node) if "[" in node else node


def _cell(name: str, q: int, wl: int = 0, extra=(), solved=()) -> Unit:
    return Unit(name, "bitcell_6t",
                [("BL", 1), ("BLB", 1), ("WL", wl), ("VDD", 1), ("VSS", 0)],
                {"q": q, "qb": 1 - q}, extra=list(extra), solved=solved)


GATES = {"wl_inv": lambda a: 1 - a, "wl_drive": lambda a: 1 - a,
         "wl_nand2": lambda a, b: 1 - a * b,
         "wl_nand3": lambda a, b, c: 1 - a * b * c}
INPUTS = {"wl_inv": 1, "wl_drive": 1, "wl_nand2": 2, "wl_nand3": 3}


def gate_unit_name(gate: str, levels) -> str:
    return f"g_{gate}_" + "".join(str(v) for v in levels)


def decoder_gates(netlist_text: str) -> list[tuple[str, list[str], str]]:
    """``(gate, input nets, output net)`` for every row-decoder instance."""
    lines = join_continuations(netlist_text)
    start = next(i for i, line in enumerate(lines)
                 if line.startswith(".subckt row_decoder "))
    gates = []
    for line in lines[start + 1:]:
        if line.startswith(".ends"):
            break
        if line.startswith("X"):
            _, *nets, vdd, vss, gate = line.split()
            if (vdd, vss) != ("VDD", "VSS") or len(nets) != INPUTS[gate] + 1:
                raise ValueError(f"row decoder: unexpected instance {line}")
            gates.append((gate, nets[:-1], nets[-1]))
    return gates


def decoder_state(gates, address: int) -> tuple[dict[str, int], dict[str, int]]:
    """At EN = 0: the level of every net, and how many instances sit in each
    (gate, input levels) unit."""
    levels = {f"A[{i}]": address >> i & 1 for i in range(7)} | {"EN": 0}
    mix: dict[str, int] = {}
    pending = list(gates)
    while pending:
        ready = [g for g in pending if all(n in levels for n in g[1])]
        if not ready:
            raise ValueError("row decoder: unresolved gate inputs")
        for gate, inputs, output in ready:
            values = [levels[n] for n in inputs]
            levels[output] = GATES[gate](*values)
            name = gate_unit_name(gate, values)
            mix[name] = mix.get(name, 0) + 1
        pending = [g for g in pending if g not in ready]
    return levels, mix


def units(faults: bool = False, clamped_dout: bool = False) -> list[Unit]:
    """``clamped_dout`` rebuilds the units of records made before ``DOUT`` was
    left open, so their logs can still be read; no new deck uses it."""
    out = [_cell("cell0", 0), _cell("cell1", 1),
           Unit("pre", "precharge",
                [("PRE_B", 0), ("BL", 1), ("BLB", 1), ("VDD", 1)])]
    for sel in (0, 1):
        out.append(Unit(f"mux{sel}", "column_mux",
                        [("SEL", sel), ("BL0", 1), ("BLB0", 1), ("BL1", 1),
                         ("BLB1", 1), ("IO", 1), ("IOB", 1), ("VDD", 1),
                         ("VSS", 0)], {"selb": 1 - sel}))
    for din in (0, 1):
        for mask in (0, 1):
            out.append(Unit(f"wd_d{din}m{mask}", "write_driver",
                            [("WR", 0), ("MASK", mask), ("DIN", din), ("IO", 1),
                             ("IOB", 1), ("VDD", 1), ("VSS", 0)],
                            {"inhibit": 1, "low0": 0, "low1": 0}))
    for q in (0, 1):
        # outp and outn are latch state, held like q; DOUT is left open
        out.append(Unit(f"sa_q{q}", "sense_amp",
                        [("BL", 1), ("BLB", 1), ("SAE", 0), ("VDD", 1),
                         ("VSS", 0), ("outp", 1), ("outn", 1), ("DOUT", q)],
                        {"q": q, "qb": 1 - q, "qn": 1 - q, "set": 0, "rst": 0},
                        free=["outp", "outn", "DOUT"],
                        open={} if clamped_dout else {"DOUT": q}))
    # The row decoder is static CMOS with unloaded outputs and no gate
    # current, so its current is the sum over its gates: one unit per gate
    # type and input vector, weighted by the netlist (see decoder_state).
    for gate, n in INPUTS.items():
        names = ["A", "B", "C"][:n]
        for code in range(2 ** n):
            bits = [code >> (n - 1 - i) & 1 for i in range(n)]
            ports = list(zip(names, bits)) + [("Y", GATES[gate](*bits)),
                                              ("VDD", 1), ("VSS", 0)]
            out.append(Unit(gate_unit_name(gate, bits), gate, ports,
                            free=["Y"]))
    for d in (0, 1):
        for q in (0, 1):
            # CLKI low: master transparent (follows D), slave holds s = not Q
            out.append(Unit(f"reg_d{d}q{q}", "input_register",
                            [("D", d), ("CLKI", 0), ("Q", q), ("VPWR", 1),
                             ("VGND", 0)],
                            {"m": d, "s": 1 - q, "sb": q}, free=["Q"]))
    out.append(Unit("clkbuf", "clock_buffer",
                    [("CLK", 0), ("CLKI", 0), ("VPWR", 1), ("VGND", 0)],
                    free=["CLKI"]))
    if faults:
        out.append(_cell("fault_wlhigh", 0, wl=1, solved=("q",)))
        # an off PMOS from BL to ground (D G S B)
        leak = ("XLEAK_fault_leaky fault_leaky_vss fault_leaky_bl "
                "fault_leaky_bl fault_leaky_bl sky130_fd_pr__pfet_01v8 "
                "L=0.15 W=1 nf=1 ad=0.29 as=0.29 pd=2.58 ps=2.58 m=100")
        out.append(_cell("fault_leaky", 0, extra=[leak]))
    return out


def join_continuations(text: str) -> list[str]:
    lines: list[str] = []
    for line in text.splitlines():
        if line.startswith("+") and lines:
            lines[-1] += " " + line[1:].strip()
        else:
            lines.append(line)
    return lines


def junction_problems(netlist_text: str) -> list[str]:
    """Device instances lacking a positive ad, as, pd or ps."""
    bad = []
    for line in join_continuations(netlist_text):
        if not line.startswith("X") or "sky130_fd_pr__" not in line:
            continue
        for key in ("ad", "as", "pd", "ps"):
            hit = re.search(rf"\s{key}=(\S+)", line)
            if not hit or float(hit.group(1)) <= 0:
                bad.append(f"{line.split()[0]}: {key}")
    return bad


def subckt_ports(netlist_text: str, name: str) -> list[str]:
    for line in join_continuations(netlist_text):
        words = line.split()
        if words[:2] == [".subckt", name]:
            return words[2:]
    raise ValueError(f"no subckt {name}")


def decoder_check_units(netlist_text: str | None = None) -> list[Unit]:
    """The whole row decoder at the recorded address, beside the gate units it
    is otherwise summed from."""
    text = netlist_text or NETLISTS["row_decoder.spice"].read_text()
    levels, mix = decoder_state(decoder_gates(text), PATTERN_ADDRESS)
    wordlines = [f"WL[{i}]" for i in range(127, -1, -1)]
    ports = [(f"A[{i}]", PATTERN_ADDRESS >> i & 1) for i in range(6, -1, -1)]
    ports += [("EN", 0)] + [(w, levels[w]) for w in wordlines]
    ports += [("VDD", 1), ("VSS", 0)]
    named = {port for port, _ in ports}
    whole = Unit("dec_whole", "row_decoder", ports,
                 {n.lower(): v for n, v in levels.items() if n not in named},
                 free=wordlines, open={w: levels[w] for w in wordlines})
    whole.solved = tuple(whole.nodes)
    return [u for u in units() if u.name in mix] + [whole]


def compare_decoder(result: dict, netlist_text: str | None = None) -> dict:
    text = netlist_text or NETLISTS["row_decoder.spice"].read_text()
    mix = decoder_state(decoder_gates(text), PATTERN_ADDRESS)[1]
    whole = result["dec_whole"]["total_a"]
    gates = sum(result[u]["total_a"] * n for u, n in mix.items())
    return {"whole_a": whole, "gate_sum_a": gates,
            "difference": abs(gates - whole) / whole}


def compose_deck(deck_id: str, sections, lib_ref: str, vdd: float, temp: float,
                 gmin: float, faults: bool = False,
                 members: list[Unit] | None = None,
                 tolerances: str = TOLERANCES) -> str:
    lines = [f"* standby leakage bench {deck_id} -- generated by bench.py",
             f"* temp={temp} C vdd={vdd} V gmin={gmin:g}"]
    lines += [f'.lib "{lib_ref}" {s}' for s in sections]
    lines += [f".temp {temp!r}", f".options gmin={gmin:g} {tolerances}"]
    lines += [f'.include "{name}"' for name in NETLISTS]
    nodesets, sources, probes = [], [], []
    for u in members or units(faults):
        for port, level in u.ports:
            volts = repr(vdd) if level else "0"
            if port not in u.free and port not in u.open:
                lines.append(f"{u.source(port)} {u.net(port)} 0 {volts}")
                sources.append(u.source(port))
        lines.append(f"X{u.name} "
                     + " ".join(u.net(p) for p, _ in u.ports) + f" {u.subckt}")
        lines += u.extra
        for name, node, level in u.forced():
            lines.append(f"{name} {node} 0 {repr(vdd) if level else '0'}")
            sources.append(name)
        for node, level in u.probes():
            nodesets.append(f"v({node})={repr(vdd) if level else '0'}")
            if probe_node(node) != node:
                lines.append(f"e_{probe_node(node)} {probe_node(node)} 0 "
                             f"{node} 0 1")
            probes.append(probe_node(node))
    lines += [f".nodeset {n}" for n in nodesets]
    lines += [".control", "set num_threads=1", "set numdgt=12", "set noaskquit",
              "op"]
    lines += [f"print i({s})" for s in sources]
    lines += [f"print v({p})" for p in probes]
    lines += ["echo DONE", ".endc", ".end", ""]
    return "\n".join(lines)


def op_finished(text: str) -> bool:
    return re.search(r"^DONE\s*$", text, re.MULTILINE) is not None


def parse_log(text: str) -> dict[str, float]:
    """``i(source)`` / ``v(node)`` -> value; empty if the run did not finish.

    A "transient op" fallback reports the end of a source ramp, not a settled
    DC solution, so such a run is rejected."""
    if "Transient op" in text or not op_finished(text):
        return {}
    return {m.group(1).lower(): float(m.group(2)) for m in re.finditer(
        r"^([iv]\([^)\s]+\)) = ([-+\d.eE]+)\s*$", text, re.MULTILINE)}


def measure(values: dict[str, float], vdd: float, faults: bool = False,
            members: list[Unit] | None = None) -> tuple[dict, list[str]]:
    """Per-unit currents (A) and the list of problems that void the point."""
    result, problems = {}, []
    if not values:
        return result, ["simulation did not finish"]
    for u in members or units(faults):
        total = supply = closure = 0.0
        missing = False
        terms = [(u.source(p), lvl, p) for p, lvl in u.ports
                 if p not in u.free and p not in u.open]
        terms += [(name, lvl, "") for name, _, lvl in u.forced()]
        forced = {}
        for source, level, port in terms:
            key = f"i({source})".lower()
            if key not in values:
                missing = True
                continue
            delivered = -values[key]
            closure += delivered
            if level:
                total += delivered
                if port in ("VDD", "VPWR"):
                    supply += delivered
            if not port:
                forced[source] = delivered
        for node, level in u.probes():
            v = values.get(f"v({probe_node(node)})".lower())
            if v is None:
                missing = True
            elif abs(v - level * vdd) > STATE_BAND * vdd:
                problems.append(f"{u.name}: {node} = {v:.4f} V, "
                                f"expected {'VDD' if level else '0'}")
        if missing:
            problems.append(f"{u.name}: missing measurement")
            continue
        if abs(closure) > CLOSURE_REL * abs(total) + CLOSURE_ABS:
            problems.append(f"{u.name}: currents do not balance ({closure:g} A)")
        # a source holding a node where the circuit does not put it supplies
        # far more than the leakage that node collects
        for source, amps in forced.items():
            if abs(amps) > abs(total) * (1 + CLOSURE_REL) + CLOSURE_ABS:
                problems.append(f"{u.name}: {source} carries {amps:g} A, more "
                                "than the unit's leakage (wrong forced level?)")
        # a block with no leaking path reads as zero within solver noise
        if total < -CLOSURE_ABS:
            problems.append(f"{u.name}: negative current {total:g} A")
        result[u.name] = {"total_a": total, "supply_a": supply,
                          "held_a": total - supply, "closure_a": closure}
    return result, problems


#: block -> (instance count, {unit: instances in the recorded pattern}, units
#: that are its possible idle states). Pattern: checkerboard array, ADDR=0,
#: DIN=0, WMASK=0, CSB=1, WEB=1, every register output equal to its pin,
#: SEL=ADDR[7]=0, DOUT latches 0. The row decoder is handled apart.
BLOCKS = {
    "bit cell": (CELLS, {"cell0": CELLS // 2, "cell1": CELLS // 2},
                 ("cell0", "cell1")),
    "precharge": (64, {"pre": 64}, ("pre",)),
    "column mux": (32, {"mux0": 32}, ("mux0", "mux1")),
    "write driver": (32, {"wd_d0m0": 32},
                     ("wd_d0m0", "wd_d0m1", "wd_d1m0", "wd_d1m1")),
    "sense amplifier": (32, {"sa_q0": 32}, ("sa_q0", "sa_q1")),
    "input register": (46, {"reg_d0q0": 44, "reg_d1q1": 2},
                       ("reg_d0q0", "reg_d0q1", "reg_d1q0", "reg_d1q1")),
    "clock buffer": (1, {"clkbuf": 1}, ("clkbuf",)),
}
PATTERN_ADDRESS = 0


def totals(result: dict, pattern: dict | None = None,
           netlist_text: str | None = None) -> dict:
    """Scaled totals: the recorded pattern, and each block in its worst state."""
    blocks = {}
    for name, (count, mix, states) in BLOCKS.items():
        if pattern and name in pattern:
            mix = pattern[name]
        if sum(mix.values()) != count:
            raise ValueError(f"{name}: pattern does not cover {count} instances")
        blocks[name] = {
            "instances": count,
            "total_a": sum(result[u]["total_a"] * n for u, n in mix.items()),
            "worst_a": count * max(result[u]["total_a"] for u in states)}
    gates = decoder_gates(netlist_text
                          or NETLISTS["row_decoder.spice"].read_text())
    by_address = [
        sum(result[u]["total_a"] * n
            for u, n in decoder_state(gates, a)[1].items())
        for a in ADDRESSES]
    blocks["row decoder"] = {"instances": 1,
                             "total_a": by_address[PATTERN_ADDRESS],
                             "worst_a": max(by_address)}
    return {"blocks": blocks,
            "total_a": sum(b["total_a"] for b in blocks.values()),
            "worst_state_a": sum(b["worst_a"] for b in blocks.values())}


def fault_totals(result: dict) -> dict:
    """The recorded-pattern total with each planted fault substituted."""
    return {
        # one word line left high: its 64 cells
        "word line high": totals(result, {"bit cell": {
            "cell0": CELLS // 2 - 64, "cell1": CELLS // 2,
            "fault_wlhigh": 64}})["total_a"],
        # a leaky device in every cell that stores 0
        "leaky device": totals(result, {"bit cell": {
            "fault_leaky": CELLS // 2, "cell1": CELLS // 2}})["total_a"],
    }


def verdict(total_a: float, limit_a: float = LIMIT_A,
            missing: list[str] = MISSING) -> str:
    """A partial total can fail the row; it can never show that it is met."""
    if total_a > limit_a:
        return "FAIL"
    return "NOT ESTABLISHED (partial total)" if missing else "PASS"
