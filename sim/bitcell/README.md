# Candidate 6T cell characterization

This experiment measures read static noise margin, DC read current and
driver-inclusive write margin on the [candidate cell](../../design/bitcell/bitcell.sch).
The pull-down, access and pull-up widths are 0.84, 0.42 and 0.42 µm,
respectively, with L = 0.15 µm. Q and QB are subcircuit ports so a bench can
break the feedback for a transfer measurement or observe the closed latch.
The experiment checks the committed SPICE export against xschem before
generating decks. The negative control lengthens just the two access gates to
8 µm in the simulated copy. Each deck contains its cell and periphery.
[Stability rows](../../spec/target-spec.md#stability-rows)

## Recorded result

The [nominal pilot](records/20261229-181739-c0a93c3.md) at TT, 25 °C and
1.80 V measured 417.153 mV read SNM, 155.686 µA read current and 602.298 mV
limiting write margin. Both polarities tripped at 600 mV. The long-channel
control failed both writes. The write fixture reached |VDS| = 2.037 V,
above the 1.95 V model limit, so the write results involve model
extrapolation. The 45-corner fleet measurements are outstanding.

## Measurements

- **Read SNM.** One array word-line inverter holds WL high. Ideal supplies
  hold both bitlines at VDD. Sweep one storage node from 0 to VDD in 400 equal
  intervals, first sensing QB on a forced-Q cell and then Q on a forced-QB
  cell, using two copies in the same DC solve. Feed the paired curves to
  `butterfly_snm`. Both stable lobes must exist and the smaller inscribed
  square must have a side greater than zero.
- **Read current.** A third, closed cell is initialized with Q low under the
  same DC bias. A zero-volt source in series with BL measures the current
  flowing from VDD into the low-Q side. The record gives amperes and the
  two storage voltages. Read current has no spec limit.
- **Write.** Each polarity has a separate fixture with the committed precharge
  circuit, write driver, 2:1 column mux and `wl_drive` inverter. Select BL0/BLB0,
  enable the mask and apply DIN. Both lines precharge, precharge releases at
  1 ns, WR starts rising at 1.5 ns and the active-low row select starts falling
  at 4 ns. The deselected pair stays precharged. Each attempt starts from the
  opposite stored value. Measure `V_DRV` as the minimum actual selected
  array-side low voltage between the rising and falling half-rail crossings
  at the access gates. The driver reference has zero inserted voltage.
  Keep any measured undershoot in the record.
- **Trip sweep.** In a repeat of that write, a series test source raises the
  low bitline to the greater of the mux output and a programmable floor.
  The mux and write driver still carry the cell and load current. Try every
  25 mV step from ground through the last step at or below VDD. The two
  levels bracketing a measured trip must be reached within 1 mV. The high
  bitline floats after precharge. For each attempt, adjust the width at the
  inverter input until the pulse measured at the loaded access gates is
  2.000 ns within 1 ps. Check the initial Q−QB before WL rises, at its
  falling half-rail crossing and again at 9 ns after WR releases. A resolved
  state has the expected sign and at least 10% of VDD differential. The
  existing `write_trip_margin` grader returns the highest grid level that
  flips and holds. An unsuccessful physical driver write or a sweep with no
  flip yields a null margin. The smaller of the two polarities must reach
  50 mV after subtracting its measured driver level.

## Loading and scope

The selected cell is at the far end of one schematic row. The word-line
load lumps the row decoder experiment's 114.29 Ω met2 strap, 43.92 fF wire
capacitance and 63/64 of its 93.46 fF gate load at the far end. The final
321.33 Ω poly tap drives the two explicit access gates in the cell. A
100 ps ramp drives the actual row inverter's input. The bitline experiment's
65 fF shunt on each of the four array bitlines and 5 fF on each common bus
represent assumed wiring and column loading. Explicit device models add
their parasitics. The periphery and cell form a reduced schematic fixture.
Column resistance, distributed extraction, the other cells' conduction
and the timing controller require integrated verification.
[Row load](../row-decoder/README.md#word-line-load) · [Column load](../bitline/README.md)

Each deck measures the device-terminal voltage extrema of the cell and
connected periphery with the bitline bench's bidirectional source convention.
The record flags model-range excursions alongside the functional grades.
Both stability rows still require statistical mismatch evidence. Hold SNM
is tracked in #24, and sizing ratification requires a later decision record.

## Run and regrade

From the repository root with the pinned sky130A PDK, xschem, ngspice and a
fleet-compatible klt on PATH, run the deterministic matrix on a host with
batch-submit access. Choose a fresh build directory for each request.

```sh
export PDK_ROOT="${PDK_ROOT:-$HOME/.ciel}"
python3 -m sim.bitcell.run run sim/bitcell/_build/matrix --record
```

The runner invokes `klt sim --backend batch --wait-for-capacity 600
--require-pdk-match`. The 45 candidates and one nominal control each
produce one read deck and two write decks. For a nominal bring-up on a
development host, use the same six decks and graders:

```sh
work=sim/bitcell/_build/nominal
python3 -m sim.bitcell.run build "$work" --nominal
klt sim "$work/request.json" --backend local-parallel --max-workers 2 \
  -o "$work/out" --report-out "$work/transport.json"
python3 -m sim.bitcell.run grade "$work" --record
```

The record links to an archive containing the exact decks, request,
raw DC curves, transient measurements, range checks, logs, tool versions
and source hashes. Extract that archive into an empty directory and run
`python3 -m sim.bitcell.run grade DIRECTORY` from the matching checkout to
recompute the table. A functional failure is recorded and returns exit 1.
A partial grid or incomplete simulator output cannot be recorded as a
complete matrix.
