# Row decoder and word-line timing

This pre-layout bench drives the seven row-address bits and EN directly on
the [xschem decoder](../../design/README.md). All 128 row drivers and their
loads are present. The results characterize EN to the last access gate. The
5.0 ns macro access path also includes CLK to EN, the cell, bitline, sense
amplifier and output. Full-macro spec verification needs those stages and
extracted parasitics.

The [45-corner record](records/20261229-012556-bfeaeb2.md) contains the per-corner
delays, slews and pulse widths, both overlap measurements, the negative
controls and the raw evidence bundle.

## Word-line load

Each row serves 64 six-transistor cells. Both 0.42 × 0.15 µm candidate
access devices in each cell contribute to the load. The
[load subcircuits](testbench/wordline.spice) represent the row as eight RC
sections of eight cells each. Geometry, capacitance and sheet resistance
are estimates held fixed while the decoder transistor models, temperature
and VDD vary. Sources are the [target decision record](../../spec/decision-records/DR-0001-target-spec.md)
and the following files in the pinned sky130A install.

| Contribution | Model per word line | Source |
|---|---|---|
| 128 access gates | Channel plate estimate ε₀ × 3.9 / 4.148 nm × W × L = 0.5245 fF per gate. Source and drain overlap each contribute 0.1029 fF (2.54e−10 F/m × 0.9642 × W). Total gate capacitance is 93.46 fF. | `libs.ref/sky130_fd_pr/spice/sky130_fd_pr__nfet_01v8.pm3.spice`, model bin 40, and its `__tt.corner.spice` multipliers. |
| Strapped row | Assumed 4.0 µm cell pitch gives a 256 µm × 0.28 µm met2 strap. Sheet resistance 0.125 Ω/□ gives 114.29 Ω. Assuming met1 underneath, area 133.86 aF/µm² and two long sides at 67.05 aF/µm give 43.92 fF to AC ground. | `libs.tech/magic/sky130A.tech`, typical `resist (allm2)/metal2` in mΩ/□ and metal2-to-metal1 `defaultoverlap` / `defaultsideoverlap`. |
| Local gate taps | One poly tie per cell from the strap, assumed 1.0 µm × 0.15 µm at 48.2 Ω/□, gives 321.33 Ω feeding two gates. Each section lumps eight parallel taps behind its met2 resistance. | Same tech file, typical `resist (allpolynonres)/active`. |
| Bitlines | Each group of 16 BL/BLB conductors shares the same common-mode excitation. It carries 16 × 65 fF across 128 attached rows. For each bitline, the 128 explicit drain overlaps supply 13.17 fF of that budget. The remaining 51.83 fF is a shunt to ground. A 1 GΩ DC return per bitline biases it to VDD between experiments. | DR-0001 read-energy bitline estimate. |

The geometric gate and strap capacitances sum to 137.39 fF per row.
The access channels and storage nodes are held at small-signal ground in
this capacitive model. Bitline displacement current through the gate-drain
overlaps is included. Read and write conduction, contact resistance, local
poly fringe, predecoder interconnect and lateral metal coupling await
bitcell or layout characterization.

## Stimulus and grading

- **Timing** runs all 45 PVT points from [the block config](../pdk.json).
  Two 10 ns cycles select rows 0 and 127. EN starts rising 1 ns into each
  cycle, with a 4.0 ns pulse between 50% crossings. EN and address ramps
  take 0.47 ns rail to rail (0.282 ns at 20–80%). Address bit *i* begins
  switching at 7.0 + 0.05 × *i* ns in the preceding cycle. The transient
  maximum step is 20 ps. The grader interpolates the actual EN and far-gate
  crossings. Delay and pulse width use half rail, rise uses 20–80%, and
  fall uses 80–20%. Both far-gate pulses must last at least 2.0 ns.
- **Logic** sweeps all 128 addresses twice at tt / 25 °C / 1.80 V, with EN
  at each rail. For each state it checks all 128 far gates. The addressed
  line must reach 80% VDD when enabled. All others, and all lines when
  disabled, must be at or below 20% VDD. The miswire control ties the bank
  input of row 0's final NAND to VDD on a copy of the exported netlist.
  Both enabled and disabled checks must detect the fault.
- **Overlap** checks all near and far taps for the sequence
  0 → 127 → 0 → 1 → 9 → 41 → 86 → 0. It exercises both directions of an
  all-bit transition, changes within and between predecode groups, and
  mixed rise/fall directions with bit skew. The corners are ss / 125 °C /
  1.62 V and ff / −40 °C / 1.95 V. Each expected pulse must cross half
  rail exactly once in each direction at each end. A positive gap must
  separate the old row's latest fall from the new row's earliest rise.
  The record reports the maximum deselected voltage across both ends,
  treating every row as deselected from 7 ns in one cycle to 1 ns in the
  next. It also reports the old far gate's peak during the next assertion.
- **Short-pulse control** repeats timing at tt / 25 °C / 1.80 V with EN
  reduced to 1.25 ns. The same pulse-width grader must fail both rows.

## Reproduce

With the PDK and ngspice from [the simulation pins](../toolchain.json),
xschem 3.4.7 and the repository's [pinned klt](../../signoff/klt-version)
on PATH, run the bench from the repository root.

```sh
KLT_SIM_BACKEND=batch python3 sim/row-decoder/run.py
```

The runner discovers sky130A through the simulation harness, regenerates
the netlist with `klt netlist --block --relative-paths`, compares its bytes
with the committed export, and dispatches the grid and controls together
through `klt sim`. If the worker already exports `KLT_SIM_BACKEND=batch`,
the environment prefix can be omitted. Batch divides the 50 decks into
jobs of at most five decks and waits up to 600 seconds per job for fleet
capacity. The execution host resolves the deck's `$PDK_ROOT` and needs the
same sky130A and ngspice versions. Use `--backend` to override backend
selection or `--workers N` to set the parallel worker count (default 2).
Each invocation keeps its inputs, ngspice samples and logs in a fresh
`_build/run-*` directory. The command exits nonzero on a failed check or
incomplete simulation.

To check one timing point locally, run the following command. The probe
grades the two far-end pulses at that PVT point.

```sh
python3 sim/row-decoder/run.py --backend local --corner tt_25c_1.80v
```

Use `--record` to append a Markdown result under `records/` and a compressed
raw bundle under `corners/<record-id>/`. An unpacked bundle is also a
standalone klt deck-list request. Its relative includes reference the frozen
DUT and load. The following commands grade the latest retained samples from the repository root.

```sh
run_dir=$(mktemp -d)
bundle=$(git ls-files 'sim/row-decoder/corners/*/run.tar.xz' | sort | tail -1)
tar -xJf "$bundle" -C "$run_dir"
python3 sim/row-decoder/run.py --regrade "$run_dir"
```
