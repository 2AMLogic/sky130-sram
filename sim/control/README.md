# Self-timed control bench (pre-layout)

The 10 ns control campaign passed all 45 regular PVT points. The grader
detected the planted early sense enable at nominal TT, hot low-voltage SS and
cold high-voltage FF. The evidence covers one loaded column, schematic
netlists and assumed lumped wire loads. [Per-corner timing and limits](records/20261230-085957-7f4bde0.md) ·
[All case grades and measurements](records/20261230-085957-7f4bde0.json) ·
[Replay decks, netlists and limiting/fault waveforms](corners/20261230-085957-7f4bde0/run.tar.xz)

## Bitline recovery at release

The original precharger coupled the rising `PRE_B` edge into both lines of
each pair as the PMOS switches turned off. The last read at SF, −40 °C,
1.95 V isolates the effect from column switching. `SEL` held steady,
and the unselected pair was at VDD at 82.0 ns. Both lines rose 26.2 mV
above VDD at the 50% `PRE_B` crossing, before the word line turned on.
The largest excursion at release in that transient was 28.6 mV on the
first read, which followed a column change. [Withdrawn run and original waveforms](records/20261230-023632-9bcd3ec.md)

Reducing each pull-up from 2 to 1 µm and the equalizer from 1 to 0.42 µm
reduced the charge coupled into the 65 fF lines. With the original launch
timing, 44 of 45 points then passed. At SF, 125 °C, 1.95 V the unselected
pair still sat 8.9 mV above VDD at 1% of the rising `PRE_B` edge after a
column change. It reached 20.8 mV at release. Lengthening the launch-stage
pull-up `MPLD3` from 0.15 to 0.30 µm gave the bitlines more time to settle
between column selection and release. At SS, 125 °C, 1.62 V, the minimum
slack to the next clock ramp fell from 0.260 to 0.100 ns (1 % of the 10 ns
cycle). At SS, −40 °C, 1.62 V, the worst clock-to-data sum rose from 4.164
to 4.327 ns. [Switch-sizing trial](records/20261230-084003-5cd8b24.md) ·
[Final timing limits](records/20261230-085957-7f4bde0.md#limits-over-the-graded-points) ·
[Precharger settling after read and write](../bitline/README.md#recorded-measurements)

Each value is the largest absolute deviation from VDD across all four lines
and five releases at a corner, measured at 50% rising `PRE_B`. The original
values come from regrading the six regular waveforms in the withdrawn run.

| Process, °C, VDD | Original (mV) | Final (mV) |
|---|---:|---:|
| `ff_-40c_1.95v` | 22.00 | 14.85 |
| `ff_25c_1.95v` | 22.05 | 15.04 |
| `fs_125c_1.95v` | 20.42 | 13.24 |
| `sf_-40c_1.95v` | 28.64 | 17.55 |
| `ss_-40c_1.62v` | 20.42 | 11.37 |
| `ss_125c_1.62v` | 20.21 | 17.80 |

The per-access JSON includes all four release voltages and the larger of
the two pair splits. The per-corner timing table uses the slower of the
measured column and reserve-amplifier decisions.

## Circuit

- The clock buffer and input registers, with 46 register clock pins in all.
- The [self-timed control block](../../design/control/README.md).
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
| Precharge and word line | never `PRE_B` < 80 % VDD while either end of word line 0 > 10 % VDD, over every sample |
| Precharge gaps (reported) | signed differences between interpolated 80 % `PRE_B` and 10 % word-line crossings, at whichever end is first on and last off |
| Precharge and write | never `PRE_B` < 80 % VDD while `WR` > 20 % VDD |
| Bitline recovery | at release, all four lines within 20 mV of VDD, above or below, and each pair within 10 mV |
| Sense enable | signed differential at the amplifier ≥ 100 mV at 50 % `SAE` |
| Enables | `EN`, `SAE` and `WR` pulse once in the cycles that need them and never otherwise |
| Data | cell holds the written value; both amplifiers return the expected value |
| Unselected rows | rows 1 to 127 stay below 20 % VDD |
| Cycle time | word line, `SAE` and `WR` off and precharge back before the next clock ramp. At the limiting corner, slack starts at the first sample with precharge back and both word-line ends low (10 ps print step, 20 ps maximum step). |
| Access time | the clock-to-data sum ≤ 5.0 ns |

The clock-to-data sum is, for the slowest read: `CLK` to `EN`, `EN` to the far
word line, word line to 100 mV, 100 mV to `SAE`, and the slowest `SAE` to
`DOUT` decision at that corner. All are measured in the same transient.

**Planted fault.** At three points the sense-amplifier gate is rewired from its
delay-line tap to the access latch. The same grader must report a sense
differential failure.

## Reproduce

The recorded toolchain used klt 0.10.9, xschem 3.4.7, ngspice 47 and the
[pinned sky130A PDK](../toolchain.json). From the repository root, submit all
45 [PVT points](../pdk.json) and the three planted faults to the batch fleet.
The request allows up to 600 seconds to wait for fleet capacity.

```sh
python3 sim/control/run.py --record --supersedes '<prior record and reason>' --backend batch
```

For a local probe on a shared dispatch worker, run one corner. This command
runs the nominal deck and its fault variant.

```sh
python3 sim/control/run.py --corner tt_25c_1.80v --fault --backend local
```

On a dedicated host, the same single-corner probe can run its two decks
together with `KLT_SIM_BACKEND=local-parallel` and the `--backend` flag omitted.

The runner checks the committed control netlist against the schematic. A record holds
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
