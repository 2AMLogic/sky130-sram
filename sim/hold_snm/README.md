# Candidate-cell hold static noise margin

At TT, 1.80 V and 25 °C the candidate 6T cell has a schematic hold SNM of
**0.708121 V**. Both butterfly lobes have the same inscribed-square side at
this deterministic nominal point. The 10 Ω Q-to-VSS control has one fixed
point and fails the measurement. [Record, tool revisions and source hashes](records/20261231-4a4ef08/record.json)

| Fixture | Fixed points found | Low lobe (V) | High lobe (V) | Limiting hold SNM (V) |
|---|---:|---:|---:|---:|
| Candidate | 3 | 0.708121 | 0.708121 | 0.708121 |
| Q shorted to VSS through 10 Ω | 1 | — | — | Failed measurement |

## Circuit and measurement

The pull-down, access and pull-up widths are 0.84, 0.42 and 0.42 µm
respectively, all with L = 0.15 µm. The schematic and SPICE export are shared
with the read/write bench prepared for #46. They use the layout reference's
six devices, terminal connections and geometry, with Q and QB exposed as
bench ports. The layout reference rounds the diffusion resistance parameters
`nrd` and `nrs` to four decimal places. [Schematic](../../design/bitcell/bitcell.sch) ·
[Layout reference](../../layout/bitcell/upstream/bitcell_6t.spice) ·
[Device comparison](../../tests/test_hold_snm.py)

Both bitlines are held at VDD. The array's final word-line inverter takes
VDD at its input and holds WL low (0.121 µV across the sweep). One copy of
the cell has Q forced and QB free. A second copy has QB forced and Q free.
The two responses are computed independently at each of 901 DC points from
0 V through VDD. The first three columns of the table are the imposed
voltage, QB with Q forced, and Q with QB forced. The next two are the
same responses for the shorted cells. The last two give the candidate and
control word-line voltages. [Executed deck](records/20261231-4a4ef08/hold.spice) ·
[DC curves (TSV)](records/20261231-4a4ef08/curves.tsv)

The butterfly grader reflects the second transfer curve about the diagonal,
finds the stable and metastable intersections and fits a square in each
lobe. The smaller side is the reported hold SNM. A missing lobe or a zero
margin fails. Regrading allows an absolute difference of one DC input step
(2 mV) in either lobe or the limiting margin. [Grader](../harness/sram_graders.py) ·
[Stability definitions](../../spec/target-spec.md#stability-rows)

This is candidate-cell characterization with ideal bitline bias. Bitline
capacitance draws zero DC current. Distributed array resistance and leakage
from other cells require an integrated bench. At the high end of the sweep
the off access NMOS has both channel terminals at 1.80 V and WL near ground,
so its signed VGS reaches approximately −1.80 V. The result uses model
extrapolation at that bias. Sizing ratification and full-array yield require
further corner, mismatch and extracted evidence. [Device-model ranges](../bitline/README.md#model-range-qualification) ·
[Open sizing decision](../../spec/target-spec.md#open-items-not-rows)

## Reproduce

From the repository root, regrade the retained curves with Python 3.12 alone.

```sh
python3 -m sim.hold_snm.run regrade sim/hold_snm/records/20261231-4a4ef08
```

To repeat the simulation, install xschem 3.4.7, ngspice 47, the klt build
identified by `tools.klt_install` in the record, and the sky130A revision in
`sim/toolchain.json`. Set `PDK_ROOT` to the directory containing sky130A
if it is outside the harness search path. Use a fresh output directory for each run.

```sh
python3 -m sim.hold_snm.run run sim/hold_snm/_build/nominal
```

The run regenerates the netlist with xschem, checks its bytes against the
shared export, and simulates the regenerated file. It writes the deck,
ngspice log, curves and JSON record together. Both commands return success
when the candidate measures a positive margin and the shorted control fails
with a single fixed point.
