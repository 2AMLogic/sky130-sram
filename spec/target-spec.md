# Target spec: sky130 6T SRAM macro

- **Status**: **RATIFIED**
- **What the status line means**: [`DR-0001`](decision-records/DR-0001-target-spec.md)
  carries these rows and its own status line was set to `RATIFIED` in the
  ratifying pull request before any review was requested, per `CLAUDE.md`
  (ratification is a merged pull request, and the status line merges with
  it). The ratification act is the merge of that pull request after the
  independent EE review and the market review of its head and the operator's
  ratification (`2am/ratification`). Until the merge every row below is a
  proposal; a new push restarts the reviews.
- **Date**: 2026-12-15 (drafted, issue #1)
- **Block kind**: `analog` (T1 evidence-tier kind; every partition of this
  macro is characterized by SPICE, there is no RTL or synthesized partition)
- **Scope**: one fixed macro, 256 words × 32 bits, single port, on `sky130_fd_pr`
  at 1.8 V. The parameterized generator is
  [`2AMLogic/sky130-sram-compiler`](https://github.com/2AMLogic/sky130-sram-compiler);
  a dual-port 8T array and a built-in ECC or BIST wrapper are out of scope.
- **Supersedes**: the DRAFT table that stood in `README.md` from the repo's
  bootstrap until this record. `README.md`'s table is now a copy of the
  summary table below, row for row.

Every value here is a **target**. Nothing in this file is a measured result:
as of 2026-12-24 `design/`, `sim/` and `layout/` hold no sized circuit, no
macro testbench result and no layout, so no row carries a "met" claim.

Issue #1 ratifies the target bounds at the `spec` stage. On 2026-12-16, at
revision `d5c5610`, Market rated the bounds then written
[`adequate-for-catalog`](https://github.com/2AMLogic/sky130-sram/pull/11#issuecomment-7755812220)
and [Judge approved](https://github.com/2AMLogic/sky130-sram/pull/11#issuecomment-7756018543)
the specification. Both verdicts predate later revisions, including the
2026-12-24 changes to the slew convention and the sense-amplifier row, and do
not cover them. Reviews of a later head are recorded on the pull request.
Changing a bound after ratification requires a new decision record.

Issue #4 owns the post-design [signoff gates](#signoff-definition). It
requires full-macro timing, noise-margin, power, layout, and integration-view
evidence to show that the implemented macro meets these targets under the
test conditions below.

## How to read this table

**Value tags** mark where a number comes from, so a reviewer can tell a
carried decision from a new proposal:

| Tag | Meaning |
|---|---|
| **[DR-0001]** | Carried unchanged from `README.md`'s DRAFT table and ratified here without a numeric change. The rationale is in [`DR-0001`](decision-records/DR-0001-target-spec.md). |
| **[P]** | Proposed or revised by this spec, with the derivation at the row and in `DR-0001`. Binding once ratified. |

**Row class** decides what evidence a row needs:

| Class | Evidence |
|---|---|
| `define` | Fixed by this spec; checked structurally (netlist and model interface, LEF and Liberty syntax, the `klt erc` spec). No PVT sweep. |
| `pvt` | Measure and report all 45 PVT corners. Grade each corner covered by the row’s bound. Read energy, write energy and standby leakage have typical-only bounds. `post-layout` rows use the parasitic model of the [modeling boundary](#parasitic-modeling-boundary). |
| `stat` | A `pvt` row that is also statistical: Monte Carlo evidence per [statistical corner matrix](#corner-matrices), graded by `klt yield`, combined with, never replacing, the 45-corner sweep. |
| `layout` | Measured on the DRC-clean, LVS-matched layout. |

**Binding corner** is a prediction from the generic behaviour of a 6T cell
and a latch sense amplifier on a 1.8 V core process, not a measurement. The
binding corner is the graded corner with the least margin to the limit once
a sweep exists.

## Summary table

The `Parameter`, `Target`, `Stretch` and `Binding corner` columns are copied
verbatim into `README.md`; keep the two tables identical row for row.

| Parameter | Target | Stretch | Binding corner | Class | Tag |
|---|---|---|---|---|---|
| Organization | 256 words × 32 bits (8,192 bits / 1 KiB), single-port synchronous with a 4-byte write mask; one bank, 128 rows × 64 columns, 2:1 column multiplexer | — | — | `define` | [DR-0001] |
| Interface | `CLK`, `CSB`, `WEB`, `WMASK[3:0]`, `ADDR[7:0]`, `DIN[31:0]`, `DOUT[31:0]`, `VDD`, `VSS`; each read appears on `DOUT` within `t_AA` of the rising `CLK` edge that samples it, and holds until the next read result | — | — | `define` | [DR-0001] |
| Supply and temperature | 1.62–1.95 V (1.80 V nominal), single `VDD` rail, −40 °C to 125 °C | — | — | `define` | [P] |
| PVT corner set | 45 corners: `tt ss ff sf fs` × −40 / 25 / 125 °C × 1.62 / 1.80 / 1.95 V, all reported | — | — | `define` | [P] |
| Clock frequency (`f_MAX`) | ≥ 100 MHz (`T_clk` ≤ 10 ns) at every corner, post-layout | ≥ 180 MHz (`T_clk` ≤ 5.56 ns) | `ss` / 125 °C / 1.62 V (predicted) | `pvt` post-layout | [DR-0001] |
| Access time (`t_AA`) | `CLK` rising to `DOUT` valid ≤ 5.0 ns at every corner, post-layout | ≤ 2.5 ns | `ss` / 125 °C / 1.62 V (predicted) | `pvt` post-layout | [P] |
| Setup time (`t_su`) | ≤ 0.50 ns for `ADDR`, `DIN`, `CSB`, `WEB`, `WMASK` at every corner | ≤ 0.25 ns | `ss` / 125 °C / 1.62 V (predicted) | `pvt` post-layout | [P] |
| Hold time (`t_h`) | ≤ 0.10 ns at every corner | ≤ 0 ns | `ff` / −40 °C / 1.95 V (predicted) | `pvt` post-layout | [P] |
| Hold static noise margin (hold SNM) | > 0 V at every corner; ≥ 6σ under local mismatch at every statistical corner (`N` ≥ 200 draws per corner) | — | `sf` / 125 °C / 1.62 V (predicted) | `stat` | [DR-0001] |
| Read static noise margin (read SNM) | > 0 V at every corner; ≥ 6σ under local mismatch at every statistical corner (`N` ≥ 200 draws per corner) | — | `sf` / 125 °C / 1.62 V (predicted) | `stat` | [DR-0001] |
| Write margin | ≥ 50 mV driver-inclusive (`V_trip − V_DRV`) at every corner with a 2.0 ns word-line pulse; ≥ 6σ under local mismatch at every statistical corner (`N` ≥ 200 draws per corner) | — | `fs` / 125 °C / 1.62 V (predicted) | `stat` | [DR-0001] |
| Sense-amplifier differential margin | both signed 6σ offset tails within ±100 mV, each leaving ≥ 10 mV at enable for a decision within `t_AA`, and σ ≤ 15 mV at each of the 20 extremes and nominal TT (`N` ≥ 200 each, seeded negative control) | both tails within ±60 mV, same 10 mV reserve at stretch `t_AA`, σ ≤ 10 mV at all 21 points | all 21 sense points graded | `stat` | [P] |
| Read energy | ≤ 15 pJ per read access at `tt` / 25 °C / 1.80 V, alternating-data pattern (design budget pending a matched measurement) | ≤ 8 pJ | `tt` / 25 °C / 1.80 V (defined condition) | `pvt` post-layout | [P] |
| Write energy | ≤ 30 pJ per write cycle at `tt` / 25 °C / 1.80 V, alternating-data pattern, all four bytes unmasked (design budget pending a matched measurement) | ≤ 16 pJ | `tt` / 25 °C / 1.80 V (defined condition) | `pvt` post-layout | [P] |
| Standby leakage current | ≤ 5 µA at `tt` / 25 °C / 1.80 V with `CSB` high and `CLK` static | ≤ 2 µA | `tt` / 25 °C / 1.80 V (defined condition) | `pvt` post-layout | [DR-0001] |
| Integration views (`views/`) | `.lib` timing and power at all 45 corners, `.lef` abstract, behavioural Verilog model, `klt erc` supply specification | — | — | `define` | [DR-0001] |
| Area | ≤ 0.18 mm² (≤ 21.97 µm² per bit), the bounding box of the DRC-clean, LVS-matched layout | ≤ 0.12 mm² (≤ 14.65 µm² per bit) | — | `layout` | [DR-0001] |
| Area-Eff | bounding box tight to the drawn content (tightness 1.0), dead margin ≤ 2.0 µm on every edge, content utilization ≥ 0.418, no single empty region ≥ 10 % of the bounding box, `economy-review` verdict `pass` | content utilization ≥ 0.45, no single empty region ≥ 5 % | — | `layout` | [P] |

## Global operating conditions

### PDK and devices

- **PDK**: `sky130A`, flavour `sky130_fd_pr`, open_pdks commit
  `f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7`, distributed via Ciel and
  also used by the sky130 SAR ADC canary. The simulation harness selects the
  model library in `sim/pdk.json` and checks the install revision and ngspice
  version against `sim/toolchain.json`. Each signoff record identifies the
  sized source revision, bench and netlist hashes, PDK revision and tool versions.
  Extracted runs also identify the layout and extraction deck used.
- **Devices**: `sky130_fd_pr__nfet_01v8` and `sky130_fd_pr__pfet_01v8` only,
  for the bitcell and for the periphery. The PDK's `special_*` SRAM devices
  are not used ([`DR-0001`](decision-records/DR-0001-target-spec.md), "PDK
  device and metal choices").
- **Mismatch model**: the `*_mm` sections of the pinned ngspice library
  enable local mismatch (`MC_MM_SWITCH = 1`, `MC_PR_SWITCH = 0`). For a
  given W and L, read the threshold coefficient from the `vth0` expression
  in the geometry bin selected by that process corner. For the candidate
  bitcell and the two sense-pair examples in DR-0001, it is 3.356 mV·µm
  for NMOS and 7.356 mV·µm for PMOS. Four NMOS bins use 7.356 mV·µm,
  and 72 PMOS bins use 5.856 mV·µm. The NMOS model also varies `voff` and `toxe`.
  At the example PMOS geometries it also varies `toxe` and `nfactor`.
  Confirm the active terms for the chosen geometry with a one-device
  `showmod` probe before the first statistical record. Every Monte Carlo
  record describes the active mismatch model and identifies the simulated
  library section, PDK revision and seed.
  [Model files and bin counts in DR-0001](decision-records/DR-0001-target-spec.md#the-pdks-sram-primitives)
- **Rules**: the standard `sky130_fd_pr` design rules as the `klt` curated
  sky130 deck enforces them (154 rules at deck content hash
  `sha256:4c9f613f8c991fb5bac882b4db0ee4a22cb6b8a6b8c93bc7e7869c2c8ceefc7a`,
  `klt` `0.10.6.dev29+gbc7d44747585`). The deck is unreleased and does not
  enforce every rule of the native PDK deck; the bitcell and array are drawn
  to the native rules as well, and the first DRC run records which native
  rules the curated deck leaves unchecked ([open items](#open-items-not-rows)).

### Supply, temperature and corners

One `VDD` rail at **1.62–1.95 V**, with signoff points at **1.62 V, 1.80 V
(nominal), and 1.95 V**. The 1.95 V ceiling is the published gate-source
and drain-source voltage magnitude limit of both 1.8 V device models.
The signoff benches must check terminal voltages against the documented
model ranges, including during switching. See
[`DR-0001`](decision-records/DR-0001-target-spec.md#c-pdk-device-and-metal-choices).
Operating temperature is **−40 °C to 125 °C**, swept at **−40 °C, 25 °C,
125 °C**. The typical point is `tt` / 25 °C / 1.80 V: the PDK's Liberty nominal
temperature, the temperature the PDK-shipped macros and the SRAM sibling
repos are characterized at, and the condition the DRAFT table named for its
leakage row, carried unchanged. The default PVT grid and the nominal
`tt_mm` campaign use 25 °C.

### External load model

Every `pvt` row is measured with this model, named **condition A**:

- every input driven by an ideal voltage source through no series
  resistance, with linear rise and fall ramps whose **20 %–80 %** transition
  time is 0.282 ns (0.47 ns from rail to rail);
- every `DOUT` pin loaded by 27.56 fF to `VSS` and nothing else;
- `CLK` with a 50 % duty cycle at the period the row names;
- no bond-pad, package, electrostatic-discharge or board model.

27.56 fF matches the largest output load in the PDK-shipped OpenRAM macro's
Liberty tables. Its slew grid ends at 0.040 ns. The 0.282 ns slew comes from
the `sky130_fd_sc_hd` transition grid and is an explicit index in this
macro's own Liberty tables. Transition times follow the
`sky130_fd_sc_hd` Liberty convention: slew thresholds 20 % and 80 %, slew
derate 1.0, delay thresholds 50 %. The same convention applies to every
input slew and output transition in this spec. The PDK-shipped OpenRAM
Liberty files use 10 % and 90 %, so their slew indices are not directly
comparable. A matched timing comparison at condition A
requires new OpenRAM characterization at the same edge (see
[`DR-0001`](decision-records/DR-0001-target-spec.md#timing-on-a-common-reference)).

## Row definitions

### Organization and interface

**256 words × 32 bits**, single port, one bank. The physical array is
**128 rows × 64 columns with a 2:1 column multiplexer**: `ADDR[6:0]` selects
one of 128 word lines. For each of the 32 data bits, `ADDR[7]` selects
one of two **complete BL/BLB pairs** for that bit's sense amplifier and
write driver. The mux connects BL and BLB from the same column and
isolates the other pair from the driver. Verify the elaborated transistor netlist by tracing both
mux choices for every bit on every word line. The two choices must reach
distinct cells, retain BL/BLB polarity and cover all 8,192 cells exactly
once across the 256 addresses. `WMASK[3:0]` is active high per byte:
`WMASK[k] = 1` writes `DIN[8k+7:8k]` into the addressed word, a cleared bit
leaves its byte unchanged. The DRAFT table fixed the external organization;
the physical split is decided in `DR-0001` ("Topology selection").

The signal names and control polarities follow the PDK-shipped OpenRAM macro
(`clk0 csb0 web0 wmask0 addr0 din0 dout0`), upper-cased and without port numbers.

| Pin | Direction | Width | Meaning |
|---|---|---|---|
| `CLK` | input | 1 | clock; inputs are sampled on its rising edge |
| `CSB` | input | 1 | chip select, active low; `CSB = 1` makes the cycle a no-op that leaves the array and `DOUT` unchanged |
| `WEB` | input | 1 | write enable, active low; `WEB = 0` with `CSB = 0` writes |
| `WMASK` | input | 4 | byte write mask, active high; ignored on a read |
| `ADDR` | input | 8 | word address |
| `DIN` | input | 32 | write data |
| `DOUT` | output | 32 | read data, valid within `t_AA` of the rising edge that samples its address and held until the next read result. Writes and deselected cycles preserve it. |
| `VDD` | inout | 1 | the single power supply rail |
| `VSS` | inout | 1 | ground |

The rising edge that samples a read also starts its `t_AA` interval.
The functional Verilog model updates `DOUT` at that edge. In hardware,
`DOUT` settles within `t_AA`. For example, at 100 MHz under condition A
with `CSB = 0` on every edge:

| Rising edge | Sampled operation | Expected result |
|---|---|---|
| 0 ns | Read address A (`WEB = 1`) | A's word appears on `DOUT` by 5 ns. |
| 10 ns | Read address B (`WEB = 1`) | B's word appears on `DOUT` by 15 ns. |
| 20 ns | Write address B (`WEB = 0`, `WMASK = 0101` binary) | Bytes 0 and 2 take their new values. Bytes 1 and 3 and the previous `DOUT` value are preserved. |
| 30 ns | Read address B (`WEB = 1`) | B's updated word appears on `DOUT` by 35 ns. |

Co-simulation checks the transistor-level macro and the behavioural model
against the same functional sequence ([integration views](#integration-views)).

### Timing rows

Measure all four timing rows under condition A at every one of the 45
corners on the extracted circuit or a validated reduction. See the
[parasitic modeling boundary](#parasitic-modeling-boundary).

- **`f_MAX`**: the macro completes every pattern of the functional suite,
  checkerboard and inverse-checkerboard reads and writes through all four
  byte masks, read-modify-write, and a walk of the address bits in both
  directions, with no error against the behavioural model, when clocked at
  `T_clk` = 10 ns. A corner fails if any pattern fails at 10 ns. The stretch
  is the same suite at `T_clk` = 5.56 ns.
- **`t_AA`**: delay from the 50 % crossing of the rising `CLK` edge that
  samples a read to the 50 % crossing of `DOUT`, taken over the latest of
  the 32 `DOUT` bits, both output transitions, for a full-swing data change
  on every read. Save the signed BL/BLB signal at sense enable in the same
  runs for the [sense-margin check](#sense-amplifier-differential-margin).
  The 5.0 ns bound is measured from the rising edge. An estimate of the
  public TT arc derated to the predicted binding corner is about 2.0 ns
  ([derivation](decision-records/DR-0001-target-spec.md#access-time-at-the-binding-corner)).
  A design that waits for the falling edge to launch the read spends the
  whole 5.0 ns before the arc starts, and cannot meet this row at 100 MHz.
- **`t_su`**, **`t_h`**: the latest and earliest 50 % crossing of each
  input at which every pattern still passes, searched on a 10 ps grid, for
  both input transitions on each pin in an operation that uses it. Record
  the pass/fail bracket and report the worst pin and transition.
  A reference input register at condition A's slew gives worst passing
  estimates of 0.26 ns setup at slow/hot/low and −0.03 ns hold at
  fast/cold/high ([binding-corner estimates](decision-records/DR-0001-target-spec.md#setup-and-hold-at-the-predicted-binding-corners)).
- **Clock pulse width**: the macro is guaranteed for a 50 % duty clock at
  every period it passes `f_MAX` for; the Liberty files carry the measured
  minimum high and low pulse widths as `min_pulse_width` constraints.

### Stability rows

Measure the three 6T-cell rows on this macro's sized bitcell with the
column load of its own position in the array (both bitlines precharged to `VDD`, word line
driven by the array's driver), pre-layout and again on the extracted bitcell.
The margins are defined so that a bigger number is always better:

- **Hold SNM**: with the word line at 0 V, fit a largest square in **each**
  lobe of the two inverter transfer curves. Report the smaller side length
  for each corner and mismatch draw (Seevinck et al., 1987). A missing
  stable lobe or a margin of 0 V fails.
- **Read SNM**: the same measurement with the word line at `VDD`, both
  bitlines held at `VDD`. Grade the smaller lobe as for hold SNM.
- **Write margin**: the driver-inclusive `V_trip − V_DRV` of the sibling
  specs. `V_trip` is the highest bitline low level, on a 25 mV grid, at
  which the selected cell flips and holds the new value within a **2.0 ns
  word-line pulse**; `V_DRV` is the low level the write driver actually
  reaches on the loaded bitline during the same pulse. Both write
  polarities are measured and the row value is the smaller. A sweep in which
  the cell does not flip at any level gives a null margin and fails the
  corner. The 50 mV limit is two grid steps, a provisional guard band. The
  macro's timing control may not deliver a word-line pulse shorter than
  2.0 ns at any period the macro is guaranteed for.

### Sense-amplifier differential margin

Use a fixed terminal order, `d = V(BL) − V(BLB)`. At the loaded sense
inputs, record the signed decision threshold `V_OS` for each mismatch draw
by sweeping `d` across the transition between output decisions. An
unresolved decision within the read deadline counts as a failed read.

At every one of the 45 PVT corners, the extracted read bench samples `d`
at sense enable. Over the addressed cells and access patterns record
`D+ = min(d)` for reads that require positive input and `D− = min(−d)`
for reads that require negative input. Both minima must reach 100 mV.
A reversed sign or a late differential fails even if `DOUT` later settles.

A first-order estimate at `ss` / 125 °C / 1.62 V puts the time to develop
100 mV on a 65 fF bitline at about 0.09 ns, using the candidate bitcell widths
([derivation](decision-records/DR-0001-target-spec.md#the-100-mv-sense-differential-at-the-binding-corner)).
It shows that the level is reachable within `t_AA`. It is not a measurement,
and the bench above still grades `D+` and `D−`.

Grade the signed offset distribution at each of the 20 statistical extremes
and at `tt_mm` / 25 °C / 1.80 V. With sample mean µ and standard deviation σ,
reserve 10 mV of the corresponding PVT input for regeneration on **each**
polarity. The upper limit for µ + 6σ is `min(100 mV, D+ − 10 mV)`.
The lower limit for µ − 6σ is `−min(100 mV, D− − 10 mV)`. For stretch,
replace the 100 mV offset cap with 60 mV and keep the 10 mV reserve.
Apply the confidence gate below to the distance to **each** limit. At
**each of the 21 points** also grade σ ≤ 15 mV (stretch ≤ 10 mV), using the
sample standard deviation of that point. This is the per-corner offset
budget: a point is not excused by a smaller σ at another point.

At each of the 21 points, test that the reserved input resolves in time.
In the loaded transient bench for each offset draw, replay the limiting
read for each polarity with the differential adjusted about that draw's
decision threshold to `V_OS + 10 mV` or `V_OS − 10 mV` at enable.
Preserve the read common mode, source impedance, enable timing and output
load. Use the measured threshold bracket to keep the applied overdrive
positive and at most 10 mV in the intended direction. Start with the opposite output and require the correct
`DOUT` transition by the original capture edge plus 5.0 ns (2.5 ns for
stretch). A wrong or late decision fails even if both tail limits pass.

For example, with `D+` = `D−` = 100 mV and σ = 15 mV, µ = +10 mV
gives an upper tail of +100 mV against a +90 mV limit. Reversing the
bias gives a lower tail of −100 mV against a −90 mV limit. Both fail.

Calibrate a seeded negative control for each polarity. Start by narrowing
one input device by 10 % of its original width. Repeat on the opposite
device with the first restored to its original width. For each side,
increase the width reduction as needed until the corresponding signed-tail
gate fails. Use the same seeds and grading procedure as for the unmodified
pair in every trial. For each polarity, record the narrowed device, the
width reduction and the observed failing bound with its limit.

### Statistical grading

Every `stat` row is graded by a `klt yield` report per statistical corner:

- a recorded seed, a sample count per corner of at least 200, and a
  deterministic negative control: a seeded degradation of the row's own
  measurement, run through the same analysis with the same seed, that the
  analysis must report as failing (for the sense-amplifier row, the
  asymmetric input pair described above);
- `target_sigma: 6` with `target_sigma_scope: "per_corner"`, so the row
  passes only where the **lower bound of the 95 % confidence interval of
  sigma-to-spec** reaches 6 against the row's limit; the point estimate is
  reported beside it and is not the pass criterion;
- a sample-size verdict of `sufficient` at the campaign's declared
  confidence-interval half-width, which can require more than 200 draws;
- combined with the 45-corner deterministic sweep, never instead of it.

The gate is deliberately the lower bound. With 200 draws a point estimate of
exactly 6.0σ gives a lower bound of 5.4σ, and a lower bound of 6 needs a
point estimate of about 6.6σ; a campaign at the 200-draw floor therefore
clears the row only with real margin, and a row that is not cleared raises
the sample count or fails, whichever the data says. No numeric yield per
array is ratified: 6σ per bit is the standing requirement and the
array-level consequence is recorded in `DR-0001`.

### Power rows

Measure all three power rows on the extracted circuit at all 45 corners.
The limits apply at `tt` / 25 °C / 1.80 V. Report the other 44 values for
characterization.

- **Read energy** and **write energy** use separate 10 ns, condition-A runs.
  Alternate reads of two preloaded complementary words so every output
  toggles. For writes, alternate complementary data to the same address
  with all four bytes enabled. At periodic steady state integrate the
  current **into** the macro supply pin over complete cycles including
  precharge and recovery. For each workload subtract the same-corner idle
  baseline and average over a whole number of two-cycle patterns:
  `E/access = VDD × (∫ I_supply dt − I_standby × elapsed time) / accesses`.
  Record the rail-current trace, integration window, idle baseline and the
  per-read or per-write result. The 15 pJ read and 30 pJ write limits are
  design budgets pending these measurements, itemized by contributor in
  [`DR-0001`](decision-records/DR-0001-target-spec.md). Only the totals are
  graded.
- **Standby leakage** uses the settled current into `VDD` with `CSB` high,
  `CLK` low, static logic levels on the other inputs and unloaded `DOUT`.
  Record the stored pattern and pin levels. Use the same stored patterns
  for the idle baseline of the corresponding energy run.

### Integration views

All views are generated by this repo's own flow from the committed netlist
and layout, never copied from the PDK-shipped macros.

- **Liberty** (`.lib`), one file per PVT corner, 45 files, named in the
  `sky130_fd_sc_hd` order (`tt_25C_1v80`, `ss_125C_1v62`, `ff_m40C_1v95`,
  and so on). NLDM tables for `CLK` to `DOUT` (`rising_edge`, non-unate) and
  for the output transitions, with `input_net_transition` indices 0.010,
  0.023, 0.053, 0.122, 0.282, 0.651, 1.500 ns and
  `total_output_net_capacitance` indices 0.00172, 0.00689, 0.01378, 0.02756
  pF; all transition indices and values use the 20 %–80 % slew thresholds of
  [condition A](#external-load-model), declared in each file's header; `setup_rising` and `hold_rising` constraint tables for `ADDR`, `DIN`,
  `CSB`, `WEB` and `WMASK` against `CLK` over 0.010, 0.282, 0.500, 1.500 ns on both
  axes; `min_pulse_width` for `CLK`; internal power per arc for a read, a
  write and a deselected cycle; and `cell_leakage_power`. Each file is
  loaded by a Liberty parser and its timing entries at condition A agree with
  the recorded SPICE measurement for that corner.
- **LEF** (`.lef`): a `CLASS BLOCK` abstract with the macro's bounding box,
  every pin of the interface table with its geometry on a routing layer a
  place-and-route tool can reach, and obstructions over the array and
  periphery. Pin names and widths match the Liberty files and the Verilog
  model. Cross-check their signal bits and supplies against the extracted
  top-level ports, including the LEF pin shapes on the corresponding nets.
- **Behavioural Verilog**: a synthesizable model with no timing constructs
  (timing lives in the Liberty files), implementing the interface contract
  above, checked against the transistor-level macro by co-simulation of the
  functional suite.
- **`klt erc` supply specification**: a JSON stackup spec for the sky130
  conductor stack from `li1` to `met5` that names `VDD` and `VSS` as the
  supply nets, and a `klt erc` report run with it on the final layout whose
  supply nets are continuous and whose antenna findings are each closed or
  waived in the record. This is the structural power-delivery evidence of
  T1 item 11; its other half is an LVS compare whose reference carried the
  supply nets.

### Area and area efficiency

- **Area**: the bounding-box area of the macro's top cell in the final
  layout, reported in mm² and per bit. The README status line carries the
  measured value. Report it against the 0.18 mm² ceiling and 0.12 mm² stretch.
- **Area-Eff**, following the `AREA-EFF` convention of
  `klayout-tools/docs/design-evidence-tiers.md`, with the metrics defined on
  a **declared content layer set** because the installed `klt economy`
  counts a top-level boundary rectangle and blanket well and implant layers
  as drawn content and reports a utilization of 1.0 for a macro that carries
  them (`DR-0001`, "Area-efficiency calibration"):
  - content layer set: `diff`, `tap`, `poly`, `li1`, `met1`, `met2`, `met3`,
    `met4`, `met5` (drawing purposes, including supply straps). Exclude
    implants, wells, `areaid` and boundary layers;
  - **tightness 1.0**: the bounding box of the content layer set equals the
    macro's bounding box on all four sides;
  - **dead margin**: the width of the empty band between the content layer
    set and the macro's bounding box on each edge, at most 2.0 µm;
  - **content utilization**: the area of the union of the content layer set
    divided by the bounding-box area, at least 0.418;
  - **largest empty region**: the largest connected region of the bounding
    box not covered by the content layer set, strictly below 10 % of the
    bounding-box area.

  The layout harness computes these with KLayout and records the method and
  the layer set with every figure; `klt economy` is cited for the same
  metrics wherever its report is not saturated.
  - **judgment layer**: an `economy-review` skill verdict of `pass` on the
    final layout, as the `AREA-EFF` convention requires. The review takes the
    content-layer-set figures above in place of any saturated `klt economy`
    field. A `revise` verdict fails the row. A `pass` does not excuse a
    failed numeric bound.

## Corner matrices

### PVT corner matrix

Process × temperature × supply, fully crossed, no pruning:

| Axis | Points |
|---|---|
| Process | `tt`, `ss`, `ff`, `sf`, `fs` (the five MOS sections of the PDK's combined ngspice library) |
| Temperature | −40 °C, 25 °C, 125 °C |
| Supply | 1.62 V, 1.80 V, 1.95 V |

5 × 3 × 3 = **45 corners**. The two skew corners are kept because read
stability and writability move in opposite directions between them in a 6T
cell. The passive-skew corners (`ll`, `hh`) are not swept: the macro uses no
resistor or capacitor, and a later decision that adds one extends this
matrix. Every corner is reported under the append-only convention of `sim/`;
a corner that fails is recorded as an open result, never dropped.

### Statistical corner matrix

Local mismatch Monte Carlo on the `*_mm` sections, per statistical row:

- **Process**: all five corners.
- **Temperature**: −40 °C and 125 °C.
- **Supply**: 1.62 V and 1.95 V.

5 × 2 × 2 = **20 statistical corners** for each of hold SNM, read SNM,
write margin and sense offset. Run the nominal `tt_mm` / 25 °C / 1.80 V
point as well. It is a reference for the three bitcell rows and a **21st
graded point for sense offset**; the sense σ bound applies at all 21. Use at least
200 draws per row and point. Keep the draws, seed, control results and
per-corner confidence report together. Each required point must pass.

## Parasitic modeling boundary

The post-layout rows are measured on a **full-array extracted netlist**: all
8,192 bitcells, 128 word lines and 64 bitline pairs with the parasitics
extracted from the committed layout by the repo's extraction flow. A reduced
deck, a critical column with dummy columns or a critical-path RC network,
may be used to iterate a design, and is then labelled **critical-path model**
in its record.

Evidence for a post-layout row is accepted from either:

1. the full-array extracted netlist; or
2. a reduced deck whose record documents how the bitline and wordline
   parasitics of all 128 rows × 64 columns are represented, including the
   half-selected columns. Compare the reduction with the full extraction
   under identical stimulus and load at the limiting corners and transitions
   for each reported metric. Record both values and their difference.
   Charge the worst observed optimistic error against the reduced model's
   margin to the limit. Use the full extraction when the error can change
   the verdict or the reduction cannot reproduce the functional result.

A reduced SPICE deck is never described as a full-array deck, and a result
from one is never described as a full-array result. A record says which of
the two it is.

## Signoff definition

The macro meets this spec when all of the following hold:

1. the layout is DRC-clean and LVS-matched on the full array under the
   `klt` sky130 deck at the recorded deck hash;
2. all 45 PVT results are recorded under the row's test condition. Timing,
   deterministic cell margins and both sense-input minima pass at all 45.
   Read energy, write energy and standby leakage pass their nominal limits.
   Post-layout results follow the modeling boundary above;
3. all four statistical rows pass the per-corner confidence and negative
   control gates at the 20 extremes. Sense offset also passes both tail
   gates, its σ limit and the timed 10 mV test at all 21 points. The
   deterministic sweep accompanies each report;
4. every `define` row passes its structural check, and the four integration
   views exist, agree with each other and agree with the recorded
   measurements;
5. `Area` and `Area-Eff` are measured on the final layout and pass, including
   the recorded `economy-review` verdict of `pass` for `Area-Eff`.

A result is not superseded by deletion; it is superseded by a later record
that says why.

## Open items (not rows)

| Item | Status | Owner |
|---|---|---|
| Bitcell transistor sizes (the pull-down, pass-gate and pull-up widths) | open; constrained by the three stability rows and the standard rules; ratified by a later decision record once characterized | bitcell characterization issue |
| Sense amplifier, write driver, precharge and timing-control sizing | open; constrained by the timing, stability and power rows | array and periphery issues |
| Word-line and bitline wire RC | open; the 2:1 split's assumed bitline length is checked at first extraction | array layout issue |
| Native-deck DRC cross-check | open; the curated `klt` deck enforces 154 of the PDK's rules and the first DRC run lists what the native deck checks that the curated one does not | first layout issue |
| Current-factor mismatch | Open. The pinned PDK models omit the current-factor (`u0`) term. Every Monte Carlo record names the multi-parameter mismatch library section selected by its simulation deck. Adding an assumed term requires a decision record. | `DR-0001` open items |
| `klt economy` saturation on boundary-carrying layouts | open; the layout harness computes the Area-Eff metrics on the content layer set until `klt economy` can exclude annotation and blanket layers | first layout issue |

## References

- [`DR-0001`](decision-records/DR-0001-target-spec.md): the decision record
  for this table (public comparison, topology, PDK choices, sibling
  decisions).
- `CLAUDE.md`: ratification route, no-relaxation rule, full-array honesty
  rule, friction protocol.
- `2AMLogic/gf180-sram` `spec/sram.md` and `2AMLogic/sg13g2-sram`
  `spec/sram.md`: the sibling specs whose margin definitions, statistical
  treatment and evidence conventions this spec adopts.
- `2AMLogic/klayout-tools` `docs/design-evidence-tiers.md`: T1 items 5, 6 and
  11 and the `AREA-EFF` convention.
- Seevinck, List and Lohstroh, "Static-noise margin analysis of MOS SRAM
  cells", IEEE Journal of Solid-State Circuits, 1987,
  doi:10.1109/jssc.1987.1052809.
- Pelgrom, Duinmaijer and Welbers, "Matching properties of MOS transistors",
  IEEE Journal of Solid-State Circuits, 1989, doi:10.1109/jssc.1989.572629.
