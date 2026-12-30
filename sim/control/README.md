# Self-timed control bench (pre-layout)

Grades the [control block](../../design/control/README.md) at the 45 PVT
points of [`../pdk.json`](../pdk.json). It closes no spec row: there is no
extraction, and only one column is complete.

**No passing record.** The grades in [`20261230-023632-9bcd3ec`](records/20261230-023632-9bcd3ec.md)
are withdrawn. The corrected grader addresses two errors:

- The original grader passed bitlines lifted above VDD at precharge release. All six regular
  corners whose waveforms it retains fail bitline recovery under the two-sided
  20 mV band (up to 28.6 mV at `sf`, −40 °C, 1.95 V).
- Sample times overstated the precharge gaps. Interpolation gives 18.9 ps
  from precharge off to word line on at `sf`, −40 °C, 1.95 V.

A superseding 45-point record has not been run. Until then the campaign is open.

## Circuit

- The clock buffer and input registers, with 46 register clock pins in all.
- The control block.
- Every gate of the row decoder. Rows 0 and 127 carry the
  [word-line RC model](../row-decoder/README.md#word-line-load); the other rows
  are unloaded.
- One 6T cell (DR-0001 candidate widths) at the far end of word line 0.
- Two bitline pairs of 65 fF per line with precharge and column mux, 5 fF on
  each common line, one write driver and one sense amplifier with 27.56 fF on
  `DOUT`.
- Multiplied instances that load `PRE_B`, `SEL`, `WR` and `SAE` as the other
  columns would, plus an assumed 44 fF of wire on each.
- A second sense amplifier on ideal ±10 mV inputs, the spec's reserve
  overdrive, clocked by the same `SAE`. It has no mismatch.

## Stimulus and checks

Ten 10 ns cycles: read 1, write 0, read 0, write 1, then a read with no gap.
Deselected cycles move the address to row 127 and the other column. The first
cell value is an initial condition.

| Check | Criterion |
|---|---|
| Word-line pulse | ≥ 2.0 ns at 50 % at the far end, every read and write |
| Precharge and word line | never `PRE_B` < 80 % VDD while word line 0 > 10 % VDD, over every sample |
| Precharge gaps (reported) | signed differences between interpolated 80 % `PRE_B` and 10 % word-line crossings, at whichever end is first on and last off |
| Precharge and write | never `PRE_B` < 80 % VDD while `WR` > 20 % VDD |
| Bitline recovery | at release, all four lines within 20 mV of VDD, above or below, and each pair within 10 mV |
| Sense enable | signed differential at the amplifier ≥ 100 mV at 50 % `SAE` |
| Enables | `EN`, `SAE` and `WR` pulse once in the cycles that need them and never otherwise |
| Data | cell holds the written value; both amplifiers return the expected value |
| Unselected rows | rows 1 to 127 stay below 20 % VDD |
| Cycle time | word line, `SAE` and `WR` off and precharge back before the next clock ramp |
| Access time | the clock-to-data sum ≤ 5.0 ns |

The clock-to-data sum is, for the slowest read: `CLK` to `EN`, `EN` to the far
word line, word line to 100 mV, 100 mV to `SAE`, and the slowest `SAE` to
`DOUT` decision at that corner. All are measured in the same transient.

**Planted fault.** At three points the sense-amplifier gate is rewired from its
delay-line tap to the access latch. The same grader must report a sense
differential failure.

## Reproduce

Needs klt, xschem, ngspice 47 and the PDK pinned in
[`../toolchain.json`](../toolchain.json). From the repository root:

```sh
python3 sim/control/run.py --record                              # 45 points + faults, batch fleet
python3 sim/control/run.py --corner tt_25c_1.80v --fault --backend local   # one point
```

The runner checks the committed netlist against the schematic. A record holds
the table, a JSON of every measurement, and a bundle with all decks and
netlists and the limiting corners' waveforms. To supersede a record from a
complete original run directory, use `--regrade RUN_DIR --record --supersedes`
with the earlier record and the reason for replacing it. The new bundle and
standalone JSON contain the same measurements. The Markdown and bundle
provenance identify the simulation and grading revisions, and the original
run directory stays intact. The withdrawn record's JSON sets `status` to
`withdrawn` and preserves the original array under
`withdrawn_results` for audit. Hermetic grader tests are in
[`../test_control.py`](../test_control.py).

## Not covered

- Wire RC beyond the word-line model and the lumped figures above, and device
  mismatch in the delay line, cell and sense amplifier.
- Model voltage ranges. The [bitline bench](../bitline/README.md#model-range-qualification)
  found excursions beyond them and this bench does not check.
- Minimum period, other input arrival times and power.
- A full read and write simulation with all blocks and columns.
