"""Compose the full-macro functional smoke deck and grade its starting contents and DOUT samples."""

import math
import re
from itertools import pairwise

from harness.wrdata import read_traces

NS = 1e-9
ROWS, BITS = 128, 32
MASK_ALL = 0b1111
PERIOD_NS = 10.0
RAMP_NS = 0.47           # 0-100 % input ramp (condition A: 0.282 ns, 20-80 %)
CLK_RISE_NS = 1.0        # start of the CLK ramp within each cycle
INPUT_MOVE_NS = 7.0      # inputs move this far into the cycle before the one that samples them
SAMPLE_NS = 5.0          # DOUT is sampled this long after the 50 % point of the read's CLK edge
HIGH, LOW = 0.9, 0.1     # logic thresholds as fractions of VDD; between them a bit is invalid
DOUT_LOAD_FF = 27.56     # condition A
INIT_RELEASE_NS = 0.5    # the switches that set the starting array contents are open from here on
INIT_CHECK_NS = 0.9      # the starting contents are graded here, before the first clock edge
INIT_RON, INIT_ROFF = "1k", "1e12"
POINT = "tt_25c_1.80v"

# One entry per clock cycle: (kind, address, DIN, WMASK). Reads carry the
# complement of the stored word on DIN with every mask bit set, so a read that
# wrote would fail its own check.
A, B = 0xA7, 0x11
OPS = [
    ("idle", 0x00, 0x00000000, 0b0000),
    ("write", A, 0xDEADBEEF, MASK_ALL),
    ("write", B, 0xCAFEBABE, MASK_ALL),
    ("write", B, 0x12345678, 0b0101),
    ("read", A, 0x21524110, MASK_ALL),
    ("read", B, 0x35CB4587, MASK_ALL),
]
STOP_NS = PERIOD_NS * len(OPS)
INSTANCE = "xmacro"


def cell_node(address, bit):
    """The true storage node behind one address and bit: column 2 * bit + ADDR[7], row ADDR[6:0]."""
    return f"{INSTANCE}.xcol_{2 * bit + (address >> 7)}.q_{address & 127}"


# Saved for the record and not graded: the control outputs and the two word lines.
PROBES = [f"{INSTANCE}.{net}" for net in ("en", "pre_b", "sae", "wr", "sel", f"wl_{A & 127}", f"wl_{B & 127}")]
CELLS = [cell_node(address, b) for address in (A, B) for b in reversed(range(BITS))]
SIGNALS = ["clk", *[f"dout{b}" for b in reversed(range(BITS))], *PROBES, *CELLS]
MASK_SWAP = "mask_swap"  # planted fault: bytes 0 and 1 take each other's mask bit


def byte_mask(wmask):
    return sum(0xFF << (8 * k) for k in range(4) if wmask >> k & 1)


def checkerboard(address):
    """The word an untouched address starts with: cell (row, column) holds (row ^ column) & 1."""
    row, way = address & 127, address >> 7
    return sum(((row ^ (2 * b + way)) & 1) << b for b in range(BITS))


def initial_word(address):
    """Every bit of a written word starts as the complement of its first write."""
    first = next((din for kind, a, din, _ in OPS if kind == "write" and a == address), None)
    return checkerboard(address) if first is None else ~first & 0xFFFFFFFF


def expected_reads(swap_mask_bits=None):
    """(cycle, address, word) of every read by the behavioural rule of views/sram_256x32.v.

    `swap_mask_bits` models the planted fault: the two mask bits reach each
    other's write drivers.
    """
    memory, reads = {}, []
    for cycle, (kind, address, din, wmask) in enumerate(OPS):
        if swap_mask_bits and kind == "write":
            i, j = swap_mask_bits
            bits = (wmask >> i & 1, wmask >> j & 1)
            wmask = wmask & ~(1 << i | 1 << j) | bits[1] << i | bits[0] << j
        if kind == "write":
            old, keep = memory.get(address, initial_word(address)), byte_mask(wmask)
            memory[address] = din & keep | old & ~keep
        elif kind == "read":
            reads.append((cycle, address, memory.get(address, initial_word(address))))
    return reads


def pin_levels(cycle):
    """Logic level of every input pin in one cycle, by the deck's net name."""
    kind, address, din, wmask = OPS[cycle]
    return {"csb": int(kind == "idle"), "web": int(kind != "write"),
            **{f"wmask{k}": wmask >> k & 1 for k in range(4)},
            **{f"addr{i}": address >> i & 1 for i in range(8)},
            **{f"din{b}": din >> b & 1 for b in range(BITS)}}


def pwl(values, vdd):
    """A source that moves to the next cycle's value INPUT_MOVE_NS into the cycle before."""
    points, last = [f"0 {values[0] * vdd:g}"], values[0]
    for cycle, value in enumerate(values[1:], 1):
        if value != last:
            start = PERIOD_NS * (cycle - 1) + INPUT_MOVE_NS
            points += [f"{start:g}n {last * vdd:g}", f"{start + RAMP_NS:g}n {value * vdd:g}"]
            last = value
    return "PWL(" + " ".join(points) + ")" if len(points) > 1 else f"{values[0] * vdd:g}"


def deck_net(pin):
    """`DIN[5]` -> `din5`: the deck's own name for a macro pin."""
    return re.sub(r"[\[\]]", "", pin).lower()


def top_ports(netlist, top="sram_256x32"):
    joined = re.sub(r"\n\+", " ", netlist)
    found = re.search(rf"(?im)^\.subckt[ \t]+{re.escape(top)}[ \t]+(.*)$", joined)
    if not found:
        raise ValueError(f"no .subckt {top} in the macro netlist")
    return found[1].split()


def plant_mask_swap(netlist):
    """The write drivers of bytes 0 and 1 take each other's registered mask bit."""
    for b in range(16):
        good = re.compile(rf"(?m)^(Xwrite_{b} \S+ )wmask_q_{b // 8}( )")
        netlist, count = good.subn(rf"\g<1>wmask_q_{1 - b // 8}\g<2>", netlist)
        if count != 1:
            raise ValueError(f"cannot find the mask pin of write driver {b} to plant the fault")
    return netlist


def initial_state(instance=INSTANCE):
    """Hold both storage nodes of every cell at their starting level until INIT_RELEASE_NS.

    One ideal switch per node ties it to its rail through INIT_RON for the
    operating point and opens before the first clock edge. (`.ic` on 16,384
    nodes makes every operating-point iteration of ngspice 47 quadratic in
    the node count.)
    """
    lines = [f".model init_sw sw(vt=0.9 vh=0.1 ron={INIT_RON} roff={INIT_ROFF})",
             f"Vinit init 0 PWL(0 1.8 {INIT_RELEASE_NS - 0.1:g}n 1.8 {INIT_RELEASE_NS:g}n 0)"]
    for column in range(2 * BITS):
        bit, way = divmod(column, 2)
        for row in range(ROWS):
            q = initial_word(way << 7 | row) >> bit & 1
            node = f"{instance}.xcol_{column}"
            lines += [f"Sq_{column}_{row} {node}.q_{row} {'vdd' if q else '0'} init 0 init_sw",
                      f"Sqb_{column}_{row} {node}.qb_{row} {'0' if q else 'vdd'} init 0 init_sw"]
    return lines


def deck(point, models, ports, netlist="sram_256x32.spice", title="smoke"):
    vdd = point.vdd
    nets = [deck_net(pin) for pin in ports]
    supplies = {"vdd": "vdd", "vss": "0"}
    inputs = sorted(pin_levels(0))
    known = {"clk", *inputs, *[f"dout{b}" for b in range(BITS)], *supplies}
    if sorted(nets) != sorted(known):
        raise ValueError(f"macro ports differ from the bench pins: {sorted(set(nets) ^ known)}")
    lines = [
        f"* macro {title} {point.corner_id} | full transistor-level sram_256x32 through its pins, "
        "schematic level, no wire parasitics",
        f'.lib "$PDK_ROOT/{models.variant}/{models.model_lib_rel}" {point.corner.name}',
        f".temp {point.temp_c:g}", ".option scale=1u",
        f".include {netlist}",
        f"Vdd vdd 0 {vdd}",
        f"Vclk clk 0 PULSE(0 {vdd} {CLK_RISE_NS}n {RAMP_NS}n {RAMP_NS}n "
        f"{PERIOD_NS / 2 - RAMP_NS:g}n {PERIOD_NS:g}n)",
        *[f"V{name} {name} 0 {pwl([pin_levels(c)[name] for c in range(len(OPS))], vdd)}" for name in inputs],
        f"{INSTANCE} " + " ".join(supplies.get(net, net) for net in nets[:47]),
        "+ " + " ".join(supplies.get(net, net) for net in nets[47:]) + " sram_256x32",
        *[f"Cdout{b} dout{b} 0 {DOUT_LOAD_FF}f" for b in range(BITS)],
        *initial_state(),
    ]
    vectors = " ".join(f"v({s})" for s in SIGNALS)
    lines += [
        ".control", "set wr_singlescale", "set wr_vecnames", "set numdgt=7", f"save {vectors}",
        f"tran 50p {STOP_NS:g}n", f"wrdata waves.dat {vectors}", "quit", ".endc", ".end",
    ]
    return "\n".join(lines) + "\n"


def read_waves(path):
    times, columns = read_traces(path, SIGNALS)
    if (times[0] != 0 or not math.isclose(times[-1], STOP_NS * NS, rel_tol=1e-9)
            or any(b <= a for a, b in pairwise(times))):
        raise ValueError(f"{path}: incomplete or unordered transient")
    return times, columns


def sample_time_ns(cycle):
    return PERIOD_NS * cycle + CLK_RISE_NS + RAMP_NS / 2 + SAMPLE_NS


def at(times, values, t_ns):
    """Linear interpolation at `t_ns`; the samples must bracket it."""
    t = t_ns * NS
    for i in range(1, len(times)):
        if times[i - 1] <= t <= times[i]:
            f = (t - times[i - 1]) / (times[i] - times[i - 1])
            return values[i - 1] + f * (values[i] - values[i - 1])
    raise ValueError(f"no samples around {t_ns:g} ns")


def read_word(times, v, nodes, t_ns, vdd):
    """The logic value of each node at `t_ns`, least significant first, and its voltage."""
    volts = [at(times, v[node], t_ns) for node in nodes]
    return [1 if x >= HIGH * vdd else 0 if x <= LOW * vdd else None for x in volts], volts


def as_hex(bits):
    return "".join("x" if None in bits[i:i + 4] else f"{sum(q << k for k, q in enumerate(bits[i:i + 4])):X}"
                   for i in reversed(range(0, BITS, 4)))


def grade(times, v, vdd):
    """Compare the starting contents of the written words and all 32 DOUT bits of every read."""
    failures, rows, initial = [], [], []

    def compare(check, cycle, address, word, bits, volts):
        for b, (bit, x) in enumerate(zip(bits, volts)):
            if bit != word >> b & 1:
                failures.append({"check": check, "cycle": cycle, "address": address, "bit": b,
                                 "expected": word >> b & 1, "observed": bit, "observed_v": x})

    for address in (A, B):
        word = initial_word(address)
        bits, volts = read_word(times, v, [cell_node(address, b) for b in range(BITS)], INIT_CHECK_NS, vdd)
        compare("initial_state", 0, address, word, bits, volts)
        initial.append({"address": f"{address:02X}", "sample_ns": INIT_CHECK_NS,
                        "expected": f"{word:08X}", "observed": as_hex(bits)})
    for cycle, address, word in expected_reads():
        t = sample_time_ns(cycle)
        bits, volts = read_word(times, v, [f"dout{b}" for b in range(BITS)], t, vdd)
        compare("read_data", cycle, address, word, bits, volts)
        rows.append({"cycle": cycle, "address": f"{address:02X}", "sample_ns": t,
                     "expected": f"{word:08X}", "observed": as_hex(bits),
                     "min_high_v": min((x for x, q in zip(volts, bits) if q == 1), default=None),
                     "max_low_v": max((x for x, q in zip(volts, bits) if q == 0), default=None)})
    return {"initial": initial, "reads": rows, "failures": failures, "pass": not failures}


def fault_detected(result):
    """The planted mask swap fails exactly the bits it must, and no others."""
    want = {("read_data", cycle, b)
            for (cycle, _, good), (_, _, bad) in zip(expected_reads(), expected_reads((0, 1)))
            for b in range(BITS) if (good ^ bad) >> b & 1}
    return bool(want) and {(f["check"], f["cycle"], f["bit"]) for f in result.get("failures", [])} == want
