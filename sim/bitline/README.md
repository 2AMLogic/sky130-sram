# One-bit bitline periphery

This bench measures the selected array-side low level, precharge recovery and
column isolation of one SRAM data bit. Each of its four array-side bitlines
carries the 65 fF lumped load assumed in DR-0001. Each common bus carries an
additional assumed 5 fF for local wiring and the receiver input. The PDK
devices contribute their own parasitics. Array RC, the cell fighting a
write, sense-amplifier decisions and macro timing require integration.
[Target specification](../../spec/target-spec.md#stability-rows) ·
[Topology and load assumptions](../../spec/decision-records/DR-0001-target-spec.md#b-topology-selection)

## Model-range qualification

**Every fixture in all 180 cases exceeds a published device-model voltage
range.** The functional measurements and timing budgets use model extrapolation.

| Voltage | NMOS range | PMOS range | Source |
|---|---|---|---|
| \|VDS\|, gate-to-either-end magnitude | up to 1.95 V | up to 1.95 V | [DR-0001, section C](../../spec/decision-records/DR-0001-target-spec.md#c-pdk-device-and-metal-choices) |
| Gate minus source (VGS) | 0 to +1.95 V | −1.95 to 0 V | SkyWater [NMOS](https://github.com/google/skywater-pdk/blob/7198cf6/docs/rules/device-details/nfet_01v8/index.rst#L10-L14) and [PMOS](https://github.com/google/skywater-pdk/blob/7198cf6/docs/rules/device-details/pfet_01v8/index.rst#L10-L14) details |
| Body minus source | −1.95 to +0.3 V | −0.1 to +1.95 V | SkyWater [NMOS](https://github.com/google/skywater-pdk/blob/7198cf6/docs/rules/device-details/nfet_01v8/index.rst#L10-L14) and [PMOS](https://github.com/google/skywater-pdk/blob/7198cf6/docs/rules/device-details/pfet_01v8/index.rst#L10-L14) details |

A case is flagged when any of its fixtures, including the idle twins and the
sizing control, leaves a range during the transient.

| VDD | Cases flagged | Cases flagged in each of `w`, `wi`, `m`, `mi`, `r`, `k` | Highest \|VDS\| or \|VGS\| | Lowest PMOS body minus source |
|---:|---:|---:|---:|---:|
| 1.62 V | 60 of 60 | 60 of 60 | 1.857 V | −0.237 V |
| 1.80 V | 60 of 60 | 60 of 60 | 2.065 V | −0.265 V |
| 1.95 V | 60 of 60 | 60 of 60 | 2.236 V | −0.286 V |

- The fixture counts use the signed terminal-voltage extrema in the case table. The
  deselected BL pass NMOS starts with its gate near 0 V and its two channel
  terminals at VDD in each fixture. At tt, 25 °C, 1.80 V, SEL=0 and DIN=0, the
  read fixture's `XMnBL1` starts at VGS = −1.80 V. The regression checks this
  mechanism in the earlier circuit across all six fixtures and 180 cases.
  [Nominal log](corners/20261230-082202-5cd8b24/tt_25c_1.80v.log) ·
  [Regression](../test_bitline_results.py)
- The enabled write forward-biases a PMOS body beyond −0.1 V at every point.
  A replay of the [earlier precharger](records/20261229-053612-2f527df.md)
  at sf, −40 °C, 1.62 V, SEL=1 located it on the write driver's
  series PMOS (`XMpLOW11` for DIN=0, `XMpLOW01` for DIN=1) during the
  1.5125 ns recovery.

The largest |VDS| is 2.236 V (`w`, sf, −40 °C, 1.95 V, SEL=1, DIN=1) and the
largest |VGS| is 2.157 V (`k`, ss, −40 °C, 1.95 V, SEL=0, DIN=0). The
record includes these peaks and the signed body and gate extrema for every fixture.

## Recorded measurements

All 180 selection and data combinations met the bench polarity and isolation
limits. All 180 emulated-read and 180 write recoveries settled within 4 ns.
The record identifies the schematic, netlist and bench inputs and the pinned
toolchain. It supersedes
[the 2 µm pull-up and 1 µm equalizer record](records/20261229-053612-2f527df.md)
following the [precharge release measurements](../control/README.md). [Characterization record](records/20261230-082202-5cd8b24.md) ·
[180-row case table (CSV)](records/20261230-082202-5cd8b24.csv) ·
[Raw ngspice decks and logs](corners/20261230-082202-5cd8b24/)

These are maxima over the whole grid. All come from flagged cases, so all are
model extrapolation.

| Quantity | Maximum | Process, temperature, VDD | SEL, DIN |
|---|---:|---|---|
| Capacitive-load `V_DRV` | 1.124 mV | fs, 125 °C, 1.95 V | 0, 1 |
| Recovery after write | 2.7425 ns | sf, −40 °C, 1.62 V | 1, either |
| Recovery after emulated read | 0.8175 ns | sf, −40 °C, 1.62 V | either, either |
| Unselected line deviation, enabled write | 1.232 mV | sf, 125 °C, 1.95 V | 0, 1 |
| Any line deviation, masked write | 0.00969 mV | ss, 125 °C, 1.80 V | 0, 1 |
| Masked pull-down gate voltage | 2.284 mV | ss, 125 °C, 1.62 V | 1, 1 |

At ss, 125 °C and 1.62 V, writing zero to column 0 reached 0.01445 mV
with eight parallel output devices and 198.38 mV with one. The increase
of 198.36 mV exceeds the 1 mV resolution.

After the slowest write recovery, the next read has an estimated
**6.4575 ns** available (10 − 0.4 − 2.7425 − 0.4 ns). After the slowest
read recovery it has **8.3825 ns**. Both estimates use the lumped loads
and the edge references below. The write fixture leaves the PMOS body range
during recovery, and the read fixture already exceeds the signed NMOS gate
range at its initial operating point. Both budgets use model extrapolation.

## Circuit

All transistors use the four-terminal sky130 standard-threshold 1.8 V models
with L = 0.15 µm for the logic, driver and precharge devices. PMOS bodies
connect to VDD and NMOS bodies to VSS. The netlists use micrometre dimensions
with ngspice `.options scale=1u`.

| Subcircuit | Function and candidate sizing |
|---|---|
| [precharge](../../design/bitline/precharge.sch) | One instance per array pair. Low `PRE_B` turns on two 1 µm PMOS pull-ups and a 0.42 µm PMOS equalizer between BL and BLB. |
| [column_mux](../../design/bitline/column_mux.sch) | `SEL = ADDR[7]` selects pair 0 or 1. A local inverter supplies its complement. Four transmission gates (2 µm NMOS and 3 µm PMOS, both L=0.30 µm to limit off-state leakage) connect only the selected BL to IO and its BLB to IOB. |
| [write_driver](../../design/bitline/write_driver.sch) | One open-drain driver per bit. A CMOS NAND generates `INHIBIT = !(WR & MASK)`. Two NORs decode the data with that inhibit. DIN=0 discharges IO, DIN=1 discharges IOB. The opposite line holds its precharge. Each pull-down uses eight parallel W=0.42 µm devices. |

`WR` is the decoded active-high write request. `MASK` is the active-high
WMASK bit for this byte. When either is low the NOR outputs hold both
pull-down gates low. This component assumes SEL and DIN settle before the
write and remain stable through release.

## Transient measurements

Each PVT point runs four independent transients, one for every fixed
`(SEL, DIN)`. The DC operating point has precharge on, WR low, and the four
bitlines at VDD. The fixtures share an ideal supply and control sources.
They begin again from that operating point for each combination.
[Stimulus and connections](stimulus.spice) · [Measurement commands](measure.ctl)

| Time (ns) | Event |
|---:|---|
| 0.600 | PRE_B starts rising, releasing both prechargers. |
| 1.000 | WR starts rising in the enabled and masked fixtures. The emulated word-line window opens. |
| 2.275–2.925 | In the separate read fixture, a current sink on the selected array line ramps from 0 to 20 µA in 50 ps, holds for 550 ps and ramps down in 50 ps. The packet removes 12 fC. DIN chooses the low side for this stimulus. WR stays low. |
| 3.000 | WR begins falling. The 2.000 ns window closes at the start of this edge. |
| 3.400 | PRE_B starts falling. Recovery timing starts here. |
| 7.400 | End of the 4.000 ns precharge observation. |

All digital transitions in the bench take 50 ps from rail to rail. The
read packet has the same edge duration. ngspice uses a maximum transient
step of 5 ps, `reltol=1e-4` and `vntol=1u`. Voltages are reported in volts
and recovery in ns. The declared voltage measurement resolution for the
sizing comparison is 1 mV. Raw values below this resolution are retained.

- **Capacitive-load `V_DRV`** is the minimum selected array-side voltage
  from 1.000 through 3.000 ns, including control slew and decode delay.
  The probed line is BL for DIN=0 or BLB for DIN=1. The output side of the
  driver and the array side of the mux are probed independently. At 3.000 ns
  the expected high side must exceed its low side by at least 0.8 V after a
  write and 50 mV after an emulated read, on both the selected pair and the
  common buses. The read drives the array side and the write drives the bus side.
- **Recovery** requires both lines within 20 mV of VDD and absolute BL–BLB
  differential at most 10 mV. From assertion through 7.400 ns, the grader
  finds the last violating solver sample and reports the time of the next
  sample relative to 3.400 ns. This bounds settling to the sample spacing.
  A pair already within both bands throughout takes zero time. A violation at
  the end produces `-1` and fails the recovery check. The record includes both
  starting line voltages at assertion and the absolute end differential.
- **Isolation** compares simultaneous fixtures at the same solver timepoints.
  Each idle twin has identical SEL, DIN, MASK and PRE_B, with WR tied low.
  For the enabled write the grader takes the peak absolute voltage difference
  from idle on BL and BLB of the unselected pair. For the masked write it
  measures both lines of both pairs while WR pulses with MASK=0. Each peak
  over 1.000–3.000 ns must be at most 10 mV. Over the entire transient the
  larger of the two masked pull-down gate voltages must stay below 100 mV.
- **Sizing control** repeats the enabled write with just one W=0.42 µm
  pull-down on each output. The strong and weak instances share the corner,
  control edges, loads and mux. The preselected comparison is SEL=0, DIN=0
  at ss, 125 °C, 1.62 V. The increase in `V_DRV` must exceed 1 mV.
- **Read budget** uses a 10 ns cycle. Measured from the previous access's
  release to the next access's deadline, allow 0.4 ns from release to
  precharge assertion and another 0.4 ns from precharge release to the next
  active edge. The intervals use the start of each edge and include the
  50 ps slews. Releasing precharge once the pair has recovered gives
  `10 − 0.4 − recovery − 0.4` ns left for the next read. The fixed 4 ns
  bench observation verifies that the pair stays recovered.

- **Terminal voltages** are taken over the whole transient across every DUT
  transistor in a fixture. The bench records peak |VDS| and the peak
  absolute gate-to-either-channel-terminal voltage. It also records signed
  body-bias and gate-bias extrema separately for NMOS and PMOS. The body
  check covers both channel ends. For signed VGS, the source is the lower
  channel voltage for NMOS and the higher for PMOS at each sample.
  [prepare.py](prepare.py) derives the probes from the netlist.
  [results.py](results.py) sets `over_model_range` using the fields in the
  frozen record and reports which limits those fields cover.

## Reproduce

From the repository root, with xschem (recorded with 3.4.7), ngspice 47 or
newer, and the sky130A install pinned in
[sim/toolchain.json](../toolchain.json), run

```sh
python3 sim/bitline/prepare.py &&
  (cd sim && python3 -m harness.cli run bitline --jobs 4 --num-threads 1)
```

The harness discovers a Ciel install or uses `SKY130_PDK_PATH` pointing at
the variant directory. The first command checks three derived netlists and
the assembled harness inputs byte for byte. Use `prepare.py --write` after
changing a schematic, stimulus or measurement. The second command runs
the 45-point matrix and prints the path of a new append-only record. Run
`results.py` on that new record too: the sizing control is checked there,
not by the harness limits. A
missing measurement or invalid simulation fails the point. A failed bench
limit appears in the record with the corner and metric.

To check the fresh sweep, substitute the record id it printed. The commands
below use the committed record.

```sh
record_id=20261230-082202-5cd8b24
python3 sim/bitline/results.py "sim/bitline/records/${record_id}.md"
python3 sim/bitline/results.py "sim/bitline/records/${record_id}.md" --csv
(cd sim && python3 -m harness.cli replay "bitline/corners/${record_id}/ss_125c_1.62v.spice")
```

The first two commands verify the sizing comparison and read the raw logs.
`s0d1` in the logs denotes SEL=0, DIN=1. In the case table, `w` and `r`
denote enabled write and emulated read, and `m` denotes masked write.
`start_bl[b]_v` and `end_diff_v` refer to the selected pair during recovery.
`other` and `selected` isolation values are peak absolute deviations from
the matching idle twin.
