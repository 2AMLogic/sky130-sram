#!/usr/bin/env python3
"""Trace the elaborated macro netlist from its pins to every storage cell.

    python3 design/macro/trace.py [NETLIST]     # default design/macro/sram_256x32.spice

The netlist is flattened to its transistors and evaluated at switch level, so
the result follows what the devices connect and not what instances are called:

- every input pin reaches exactly one input register on the one buffered clock;
- for each of the 128 codes on the registered `ADDR[6:0]`, with the word-line
  enable high, exactly one word line is high, and a different one per code;
- for each value of the registered `ADDR[7]`, each data bit's common lines
  conduct to one complete bitline pair and to nothing else, the two values
  reach different pairs, and BL and BLB stay on their own sides;
- with precharge asserted, every bitline is driven high;
- each cell is a six-transistor latch whose storage nodes no other device
  touches, and the 256 x 32 address map reaches all 8,192 cells exactly once.

Exit 0 when every check holds, else 1 with one line per problem.
"""

import argparse
import sys
from collections import defaultdict
from pathlib import Path

NETLIST = Path(__file__).resolve().parent / "sram_256x32.spice"
TOP = "sram_256x32"
ROWS, BITS, WAYS = 128, 32, 2
DEVICES = {"sky130_fd_pr__nfet_01v8": "n", "sky130_fd_pr__pfet_01v8": "p"}
VDD, VSS = "vdd", "vss"
INPUTS = (["csb", "web"] + [f"wmask[{k}]" for k in range(4)] + [f"addr[{i}]" for i in range(8)]
          + [f"din[{b}]" for b in range(BITS)])


def cards(text):
    """Logical SPICE cards in lower case: comments dropped, `+` lines joined as ngspice joins them."""
    out = []
    for raw in text.splitlines():
        line = raw.strip().lower()
        if not line or line.startswith("*"):
            continue
        if line.startswith("+"):
            if not out:
                raise ValueError("a continuation line precedes every card")
            out[-1] += " " + line[1:]
        else:
            out.append(line)
    return out


def parse(text):
    """Subcircuit name -> (ports, [(instance, nets, cell)])."""
    subckts, current = {}, None
    for card in cards(text):
        words = card.split()
        if words[0] == ".subckt":
            if current is not None or words[1] in subckts:
                raise ValueError(f"nested or repeated .subckt {words[1]}")
            current = subckts[words[1]] = (words[2:], [])
        elif words[0] == ".ends":
            current = None
        elif words[0].startswith("x"):
            if current is None:
                raise ValueError(f"instance {words[0]} outside a subcircuit")
            plain = [w for w in words[1:] if "=" not in w]
            current[1].append((words[0], plain[:-1], plain[-1]))
        elif not words[0].startswith("."):
            raise ValueError(f"unsupported card: {card[:60]}")
    return subckts


class Flat:
    """The netlist below `top`: every transistor and every block instance, on global nets."""

    def __init__(self, subckts, top=TOP):
        if top not in subckts:
            raise ValueError(f"no .subckt {top}")
        self.ports = subckts[top][0]
        self.devices = []                   # (path, kind, drain, gate, source, bulk)
        self.instances = defaultdict(list)  # cell -> [(path, {port: net})]
        self._walk(subckts, top, "", {port: port for port in self.ports})

    def _walk(self, subckts, cell, path, bound):
        for name, nets, child in subckts[cell][1]:
            here = f"{path}{name}"
            nets = [bound.get(net) or f"{path}{net}" for net in nets]
            if child in DEVICES:
                if len(nets) != 4:
                    raise ValueError(f"{here}: a transistor needs four nets")
                self.devices.append((here, DEVICES[child], *nets))
            elif child in subckts:
                ports = subckts[child][0]
                if len(ports) != len(nets):
                    raise ValueError(f"{here}: {len(nets)} nets on the {len(ports)} ports of {child}")
                binding = dict(zip(ports, nets))
                self.instances[child].append((here, binding))
                self._walk(subckts, child, here + ".", binding)
            else:
                raise ValueError(f"{here}: unknown subcircuit {child}")


class Switches:
    """Switch-level view: a transistor conducts, isolates, or is unknown, by its gate."""

    def __init__(self, devices):
        self.channel = defaultdict(list)
        for device in devices:
            _, _, drain, _, source, _ = device
            self.channel[drain].append(device)
            self.channel[source].append(device)

    def _state(self, device, forced, memo, busy):
        gate = self.value(device[3], forced, memo, busy)
        return None if gate is None else gate == (1 if device[1] == "n" else 0)

    def reach(self, net, forced, memo, maybe=False, busy=frozenset()):
        """Nets joined to `net` through conducting channels (`maybe`: or unknown ones),
        and the levels of the rails and forced nets met. Those end the walk."""
        seen, levels, todo = {net}, set(), [net]
        while todo:
            for device in self.channel[todo.pop()]:
                state = self._state(device, forced, memo, busy)
                if state is False or (state is None and not maybe):
                    continue
                for other in (device[2], device[4]):
                    if other in forced or other in (VDD, VSS):
                        levels.add(forced[other] if other in forced else int(other == VDD))
                    elif other not in seen:
                        seen.add(other)
                        todo.append(other)
        return seen, levels

    def value(self, net, forced, memo, busy=frozenset()):
        """1 or 0 when the net is driven to one level and cannot reach the other; else None."""
        if net in forced:
            return forced[net]
        if net in (VDD, VSS):
            return int(net == VDD)
        if net in memo:
            return memo[net]
        if net in busy:
            return None  # feedback: a latch has no combinational value
        busy = busy | {net}
        driven = self.reach(net, forced, memo, busy=busy)[1]
        possible = self.reach(net, forced, memo, maybe=True, busy=busy)[1]
        memo[net] = next(iter(driven)) if len(driven) == 1 and possible == driven else None
        return memo[net]


def trace(text):
    """Problems found in the netlist `text`, and the address map {(address, bit): cell path}."""
    try:
        flat = Flat(parse(text))
    except ValueError as exc:
        return [str(exc)], {}
    problems = []

    def one(cell, what, **wanted):
        found = [(path, nets) for path, nets in flat.instances[cell]
                 if all(nets.get(port) == net for port, net in wanted.items())]
        if len(found) != 1:
            problems.append(f"{what}: {len(found)} {cell} instances, expected 1")
            return None
        return found[0][1]

    # Pins to registers, on one buffered clock.
    buffer = one("clock_buffer", "CLK", clk="clk")
    control = one("control", "control block")
    registers = flat.instances["input_register"]
    if len(registers) != len(INPUTS):
        problems.append(f"{len(registers)} input registers, expected {len(INPUTS)}")
    q = {}
    for pin in INPUTS:
        register = one("input_register", pin.upper(), d=pin)
        if register:
            q[pin] = register["q"]
    if problems or buffer is None or control is None:
        return problems, {}
    clki = buffer["clki"]
    if any(nets["clki"] != clki for _, nets in registers) or control["clki"] != clki:
        problems.append("a register or the control block is not on the buffered clock")
    if len(set(q.values())) != len(q):
        problems.append("two input registers share an output net")
    for port, pin in (("csb_q", "csb"), ("web_q", "web"), ("addr7_q", "addr[7]")):
        if control[port] != q[pin]:
            problems.append(f"control {port.upper()} is not the registered {pin.upper()}")

    # Cells: six transistors each, storage nodes private, one cell per (bitline, word line).
    touching, inside = defaultdict(set), defaultdict(set)
    for device in flat.devices:
        path, kind, drain, gate, source, bulk = device
        for net in (drain, gate, source, bulk):
            touching[net].add(path)
        inside[path.rsplit(".", 1)[0]].add((kind, frozenset((drain, source)), gate))
    cells, partner, storage = defaultdict(list), {}, set()
    for path, n in flat.instances["bitcell"]:
        bl, blb, wl, cq, cqb = n["bl"], n["blb"], n["wl"], n["q"], n["qb"]
        latch = {("n", frozenset((bl, cq)), wl), ("n", frozenset((blb, cqb)), wl),
                 ("p", frozenset((cq, VDD)), cqb), ("n", frozenset((cq, VSS)), cqb),
                 ("p", frozenset((cqb, VDD)), cq), ("n", frozenset((cqb, VSS)), cq)}
        if inside[path] != latch or n["vdd"] != VDD or n["vss"] != VSS:
            problems.append(f"{path}: not a 6T cell between its bitlines, word line and the rails")
        if any(not device.startswith(path + ".") for node in (cq, cqb) for device in touching[node]):
            problems.append(f"{path}: a storage node is shared with a device outside the cell")
        if cq in storage or cqb in storage or cq == cqb:
            problems.append(f"{path}: a storage node is shared with another cell")
        storage.update((cq, cqb))
        cells[bl, wl].append(path)
        if partner.setdefault(bl, blb) != blb:
            problems.append(f"{path}: bitline {bl} is paired with two complements")
    wordlines = sorted({wl for _, wl in cells})
    if len(flat.instances["bitcell"]) != ROWS * BITS * WAYS:
        problems.append(f"{len(flat.instances['bitcell'])} cells, expected {ROWS * BITS * WAYS}")
    if problems:
        return problems[:20], {}

    # Row decode: one word line per ADDR[6:0] code, none with the enable low.
    switches = Switches(flat.devices)
    row_bits = {q[f"addr[{i}]"]: i for i in range(7)}
    low = {**dict.fromkeys(row_bits, 0), control["en"]: 0}
    if any(switches.value(wl, low, memo := {}) != 0 for wl in wordlines):
        problems.append("a word line is not low with the enable low")
    selected = {}
    for code in range(ROWS):
        forced, memo = {**{net: code >> i & 1 for net, i in row_bits.items()}, control["en"]: 1}, {}
        levels = {wl: switches.value(wl, forced, memo) for wl in wordlines}
        high = [wl for wl, level in levels.items() if level == 1]
        if len(high) != 1 or any(level is None for level in levels.values()):
            problems.append(f"ADDR[6:0] = {code}: {len(high)} word lines high, expected 1")
        else:
            selected[code] = high[0]
    if len(set(selected.values())) != len(selected):
        problems.append("two ADDR[6:0] codes select the same word line")

    # Column select: each ADDR[7] value joins a bit's common lines to one whole pair.
    quiet = {**dict.fromkeys(wordlines, 0), control["pre_b"]: 1, control["wr"]: 0}
    pairs, claimed = {}, {}
    for way in range(WAYS):
        forced, memo = {**quiet, q["addr[7]"]: way}, {}
        if switches.value(control["sel"], forced, memo) is None:
            problems.append(f"ADDR[7] = {way}: the column select is undetermined")
        for bit in range(BITS):
            amp = one("sense_amp", f"DOUT[{bit}]", dout=f"dout[{bit}]")
            if amp is None:
                continue
            driver = one("write_driver", f"bit {bit} write driver", io=amp["bl"], iob=amp["blb"],
                         din=q[f"din[{bit}]"], mask=q[f"wmask[{bit // 8}]"], wr=control["wr"])
            if driver is None or amp["sae"] != control["sae"]:
                problems.append(f"bit {bit}: write driver or sense enable is miswired")
            sides = []
            for common in (amp["bl"], amp["blb"]):
                joined, _ = switches.reach(common, forced, memo)
                possible, levels = switches.reach(common, forced, memo, maybe=True)
                sides.append(joined - {common} if joined == possible and not levels else None)
            if None in sides or [len(s) for s in sides] != [1, 1]:
                problems.append(f"ADDR[7] = {way}, bit {bit}: the common lines do not reach one isolated pair")
                continue
            bl, blb = next(iter(sides[0])), next(iter(sides[1]))
            if partner.get(bl) != blb:
                problems.append(f"ADDR[7] = {way}, bit {bit}: {bl} and {blb} are not the BL and BLB of one column")
            elif bl in claimed:
                problems.append(f"ADDR[7] = {way}, bit {bit}: pair {bl} is also selected for "
                                f"ADDR[7] = {claimed[bl][0]}, bit {claimed[bl][1]}")
            else:
                claimed[bl] = (way, bit)
                pairs[way, bit] = bl

    # Precharge: with it asserted, every bitline of every pair is driven high.
    charging, memo = {**quiet, control["pre_b"]: 0, q["addr[7]"]: 0}, {}
    floating = [line for pair in partner.items() for line in pair
                if switches.value(line, charging, memo) != 1]
    if floating:
        problems.append(f"{len(floating)} bitlines are not driven high by precharge, first {floating[0]}")

    # The address map: all 256 x 32 positions, each on its own cell.
    reached = {}
    for address in range(ROWS * WAYS):
        for bit in range(BITS):
            bl, wl = pairs.get((address >> 7, bit)), selected.get(address & 127)
            found = cells.get((bl, wl), [])
            if len(found) != 1:
                problems.append(f"address {address}, bit {bit}: {len(found)} cells, expected 1")
            else:
                reached[address, bit] = found[0]
    if len(set(reached.values())) != len(flat.instances["bitcell"]):
        problems.append(f"the address map reaches {len(set(reached.values()))} distinct cells "
                        f"of {len(flat.instances['bitcell'])}")
    return problems[:20], reached


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("netlist", nargs="?", type=Path, default=NETLIST)
    args = parser.parse_args(argv)
    problems, reached = trace(args.netlist.read_text(encoding="utf-8"))
    for problem in problems:
        print(f"FAIL {problem}")
    if problems:
        return 1
    print(f"PASS {args.netlist.name}: {ROWS * WAYS} addresses x {BITS} bits reach "
          f"{len(set(reached.values()))} distinct cells, one each")
    return 0


if __name__ == "__main__":
    sys.exit(main())
