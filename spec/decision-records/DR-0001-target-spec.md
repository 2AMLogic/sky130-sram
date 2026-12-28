# DR-0001: Target specification of the 256 × 32 sky130 6T SRAM macro

- **Status**: RATIFIED
- **What the status line means**: this line was set to `RATIFIED` in the
  ratifying pull request, before any review was requested, per `CLAUDE.md`
  ("ratification is a merged PR, and the status line merges with it"). The
  ratification act is the merge of that pull request after the independent EE
  review and the market review of its head and the operator's ratification
  (`2am/ratification`); until the merge every row this record decides is a
  proposal, and a new push restarts the reviews. The record was opened at
  `Status: proposed` in the same pull request's first commit.
- **Date**: 2026-12-15
- **Decided by**: Builder agent, issue #1 (the drafting party only; the
  ratification act is described above, and this record does not ratify
  itself).
- **Decides**: every row of [`spec/target-spec.md`](../target-spec.md), the
  table `README.md` carries, and the design decisions behind them: the
  topology, the PDK devices and metals, and what is adopted from the sibling
  SRAM repos.
- **Related**: `CLAUDE.md` (ratification route, no-relaxation rule,
  full-array honesty rule, friction protocol); `2AMLogic/sky130-sram-compiler`
  (the generator this fixed macro is the reference instance of);
  `2AMLogic/gf180-sram` and `2AMLogic/sg13g2-sram` (the SRAM siblings whose
  methodology is reused).

## Context

`README.md` opened this repo with a DRAFT target table of eight rows and
marked every row `DRAFT` until issue #1 closed. Issue #1 ratifies the
`spec`-stage target bounds in this record. On 2026-12-16, at revision
`d5c5610`, Market rated the bounds then written
[`adequate-for-catalog`](https://github.com/2AMLogic/sky130-sram/pull/11#issuecomment-7755812220)
and [Judge approved the specification](https://github.com/2AMLogic/sky130-sram/pull/11#issuecomment-7756018543).
Both verdicts predate later revisions, including
[the 2026-12-24 changes](#revision-of-2026-12-24-ee-findings-f1-to-f6), and do
not cover them.

No row has been measured. Every figure in this record about this macro is a
target or an estimate: as of 2026-12-24 there is no sized circuit, no macro
testbench result and no layout.

Issue #4 owns the post-design gates for full-macro timing, noise-margin,
power, layout, and integration-view evidence. The ratified bounds supply the
acceptance conditions for those gates. The repo has a functional Verilog
model, a pin checker and a simulator harness. The sized transistor netlist,
macro SPICE benches, layout stream and characterized physical views are
outstanding.

The DRAFT table fixed the organization, the supply and temperature range, the
frequency target and stretch, the 6σ statistical requirement, the sample
count, the leakage and area bounds and the deliverable views. It left five
things the issue names open, and this record decides them:

1. the macro's synchronous interface and the banking and multiplexing
   architecture;
2. the bitcell: which devices, under which rules, at which ratios;
3. the numeric bounds of the rows the DRAFT table named without a number
   (setup, hold, access time, read and write energy, sense-amplifier margin)
   and the two area bounds as separate rows;
4. the corner matrix and the statistical matrix;
5. the boundary with the compiler repo and the adopt-or-keep decision for
   each sibling methodology.

Three public sources anchor the numbers, read on 2026-12-15 and cited below
by identity, not by location: the `sky130A` PDK at open_pdks
`f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7`, the OpenRAM sky130 technology
files in `VLSIDA/OpenRAM` at branch `stable`, and the committed records of
`2AMLogic/sky130-sram-compiler`.

## Public comparison

### PDK-shipped OpenRAM macros

`sky130A` ships `libs.ref/sky130_sram_macros`: OpenRAM-generated 1 kB and
2 kB macros, all **dual-port `1rw1r`** (one read/write port and one read-only
port, 8T cells). The two published 256-word × 32-bit macros provide Liberty
and LEF reference values. Their [published views](https://github.com/VLSIDA/sky130_sram_macros/tree/965df150c754fe2b3f93a0bd1f9883eb114279b2)
identify the timing arcs and operating corners.

| Quantity | `sky130_sram_1kbyte_1rw1r_32x256_8` (current) | `sram_1rw1r_32_256_8_sky130` (earlier generation) |
|---|---|---|
| Organization | 256 words × 32 bits, 4-byte write mask, 1rw1r | same |
| LEF size | 479.78 × 397.5 µm = 0.1907 mm², 23.28 µm² per bit | 376.48 × 446.235 µm = 0.1680 mm², 20.51 µm² per bit |
| Liberty corners | TT, 1.8 V, 25 °C only | 7: FF / SS / TT at 1.8 V 25 °C; TT at 1.7 V, 1.9 V, 0 °C, 100 °C |
| `CLK` to `DOUT` (cell delay) | 0.339 to 0.484 ns | 0.339 to 0.654 ns; the TT 1.8 V 100 °C file reads 5.919 to 7.834 ns |
| Setup / hold | 0.103 ns / −0.056 ns | 0.165 ns / −0.052 ns |
| Min pulse width, minimum period | 0.8955 ns, 1.791 ns | 0.0535 to 0.9405 ns (derived as half the access time in the older OpenRAM), period twice that |
| Standby leakage at TT / 25 °C / 1.8 V | Analytical model, both ports disabled on a 1RW1R macro: 9.516 µW = 5.29 µA | Modeled 1RW1R Liberty value: 9.512 µW = 5.28 µA |
| Output load range | 0.00172 to 0.02756 pF | same |
| Timing convention | inputs `setup_rising`; read data a `falling_edge` arc from `clk0` | same |

This macro adopts the signal names and control polarities. It uses `CLK`,
`CSB`, `WEB`, `WMASK`, `ADDR`, `DIN` and `DOUT`, with `CSB` and `WEB`
active low and `WMASK` active high. The output timing contract is defined
in [the spec](../target-spec.md#organization-and-interface).

### Single-port area benchmark

The [AUCOHL DFFRAM OpenRAM benchmark](https://github.com/AUCOHL/DFFRAM/blob/4191be8037f4430859e8ce612e1e0be76e4236fa/benchmarks/openram/README.md#single-port-1rw)
generated a sky130 OpenRAM 1RW layout with 256 words × 32 bits and four
byte enables. Its GDS boundary and matching LEF measure 480.995 × 223.055 µm
(0.1073 mm²). The behavioral model passed readback with all 16 masks covered.
The layout produced 657 KLayout DRC markers. The published single-port
results establish physical area and behavioral read/write operation.

The 0.18 mm² ceiling allows another 0.0727 mm² (about 68 %) over that
footprint. This is a planning allowance for a logic-rule 6T array and its
periphery, power routing, and spacing or routing changes needed to meet DRC
and LVS. The 0.12 mm² stretch leaves about 12 % above the same benchmark
and gives the layout effort a tighter target. Both bounds are graded on
the completed DRC-clean, LVS-matched layout.

### Timing on a common reference

The current published 1RW1R macro's 1.791 ns minimum period (about 558 MHz),
0.103 ns setup and −0.056 ns hold are analytical TT / 25 °C / 1.8 V entries.
The setup and hold tables cover clock and input slews up to 0.040 ns. The
earlier model covers seven corners and includes a 5.9 ns falling-edge arc
at TT / 100 °C, reinforcing the need to characterize this macro across all
45 corners.

OpenRAM captures the address on the rising edge and launches the read on
the falling edge. At TT / 25 °C / 1.8 V, a 0.040 ns clock slew and a
27.56 fF output load, the published falling-edge to `DOUT` arc is 0.484 ns.
At 100 MHz and 50 % duty cycle the capture-to-output delay is therefore
5.000 ns + 0.484 ns = 5.484 ns at that published point. This macro's 5.0 ns
target starts at the rising capture edge. The 27.56 fF load and typical PVT
point match condition A. Its 0.282 ns slew (20 %–80 %, the
`sky130_fd_sc_hd` Liberty thresholds) lies outside the published grid, which
is indexed at 10 %–90 % thresholds.
A numerical comparison at condition A needs both macros evaluated at
the same slew, load, PVT point and clock period, with access time measured
from address capture. The public analytical data provide no matched
`f_MAX`, `t_AA`, `t_su` or `t_h` for that condition.

### Access time at the binding corner

The `t_AA` bound is graded at all 45 corners and is predicted to bind at
`ss` / 125 °C / 1.62 V. The public 0.484 ns arc is a TT / 25 °C / 1.8 V
entry, so it is derated here before it is used as a reference.

- The PDK has no `sky130_fd_sc_hd` Liberty at `ss` / 125 °C / 1.62 V. The
  nearest hot slow file is `ss_100C_1v60`.
- The factor is the ratio of `ss_100C_1v60` to `tt_025C_1v80` cell delay at
  the same table entry, for `inv_1`, `inv_2`, `nand2_1`, `nor2_1`, `buf_4`,
  `and3_1`, `mux2_1` and the `dfxtp_1` clock-to-Q, both output edges, input
  slews from 0.04 to 0.3 ns and loads from 0.004 to 0.06 pF. It ranges from
  1.73 to 3.77. The largest is used.
- Extrapolating from 100 °C to 125 °C with a mobility law
  `(398 K / 373 K)^1.5` adds a factor of 1.10. This is an assumption. The
  0.02 V by which 1.62 V exceeds the file's 1.60 V is not credited.
- The derated arc is `0.484 ns × 3.77 × 1.10` ≈ **2.0 ns**.

This is an estimate from standard cells applied to an analytical OpenRAM
figure. It does not model the bitline signal development of a 6T column and
is not a measurement of either macro. Two consequences:

- A half-cycle launch does not fit. OpenRAM's convention at 100 MHz gives
  5.484 ns at TT and about 7.0 ns derated, both above 5.0 ns. This macro's
  read therefore has to start from the rising capture edge under its own
  timing control.
- Started from that edge, the derated arc leaves about 3.0 ns of the 5.0 ns
  to the limit for what the arc does not cover. The 2.5 ns stretch leaves
  about 0.5 ns and is correspondingly aggressive.

The bound is unchanged at 5.0 ns. It is the half-cycle allocation to the
consumer, and the estimate shows the room left at the binding corner rather
than deriving the limit.

### Setup and hold at the predicted binding corners

We simulated the input register from the public 1 kB 1RW1R macro at the
two specified PVT points. Use the `sky130_fd_bd_sram__openram_dff`
subcircuit in `sky130_sram_1kbyte_1rw1r_32x256_8.spice` from the pinned
PDK, ngspice 47 with mismatch off, and a lumped 27.56 fF load on Q.
Drive D and CLK directly with condition A's 0.47 ns linear ramps
(0.282 ns between 20 % and 80 %). This includes the input slew that the
public TT Liberty constraint tables omit.

| Constraint and corner | Rising D, fail / pass (ns) | Falling D, fail / pass (ns) |
|---|---|---|
| Setup, `ss` / 125 °C / 1.62 V | 0.18 / **0.19** | 0.25 / **0.26** |
| Hold, `ff` / −40 °C / 1.95 V | −0.04 / **−0.03** | −0.17 / **−0.16** |

To reproduce the brackets, use a 2 ps transient step and a 10 ns, 50 %
clock with rising midpoints at 3 and 13 ns. Capture the opposite bit on
the first edge. For setup, switch D to the required value at
`13 ns − separation`. For hold, switch D to that value at 10 ns and
back at `13 ns + separation`. All times refer to 50 % crossings.
Search separation on a 10 ps grid. Require Q within 10 % of the correct
rail at 15.9 ns and clock-to-Q (50 % to 50 %) at most 1.10 times its
value with 2 ns separation for the same corner and direction. For Q
rise/fall the reference delays are 0.278/0.368 ns at SS and
0.101/0.135 ns at FF.

The worse passing setup estimate is **0.26 ns**, leaving **0.24 ns** of
the 0.50 ns budget for excess data delay relative to clock. The worse
passing hold estimate is **−0.03 ns**, leaving **0.13 ns** of the 0.10 ns
budget for excess clock delay relative to data. Both targets are kept.
These are single-register feasibility estimates. Clock distribution,
pin buffering, internal slew, fanout and extracted routing determine the
actual worst pin and the limits at all 45 corners.

### The 100 mV sense differential at the binding corner

The bitline develops `ΔV ≈ I_cell · t_sense / C_BL`, so reaching 100 mV takes
`t_sense ≈ C_BL · ΔV / I_cell`.

- `C_BL` = 65 fF per bitline, the figure this record assumes for the energy
  rows. It is not extracted.
- `I_cell` = **70 µA** at `ss` / 125 °C / 1.62 V, with the bitline at 1.52 V
  (70.8 µA at 1.62 V). This is one DC operating point of one schematic cell
  with the candidate widths (pull-down 0.84 µm, access and pull-up 0.42 µm,
  all L = 0.15 µm), on the pinned open_pdks revision with ngspice 47. The
  deck is below. Set `$PDK_ROOT` to a literal path before running it.
- The same run puts an unselected access device at 2.5 pA. The 127
  unselected taps on a bitline then total about 0.3 nA, which is negligible
  beside `I_cell`.

`t_sense` ≈ 65 fF × 100 mV / 70 µA ≈ **0.09 ns**. The
[access-time estimate](#access-time-at-the-binding-corner) leaves about
3.0 ns of the 5.0 ns `t_AA` bound beyond the derated public arc, for what
that arc does not cover. At a quarter of the current, or four times the
capacitance, the time is about 0.37 ns. **100 mV is therefore reachable at
this corner, and the value is kept.**

The estimate has limits. It leaves out word-line rise time, bitline and
word-line wire RC, the column multiplexer's series resistance, cell mismatch
and the sense-enable timing margin. The bitcell widths are not ratified, so a
narrower access or pull-down device needs this figure redone. It shows that
the level can be developed, not that 100 mV is the best level. The level
allocates 90 mV to offset and 10 mV to regeneration when the delivered
input is at its 100 mV minimum. The extracted read bench grades `D+` and
`D−` at all 45 corners.

As a check on the 10 mV allocation, we simulated the published 1 kB
1RW1R macro's `sky130_fd_bd_sram__openram_sense_amp` subcircuit in
ngspice 47 at `ss` / 125 °C / 1.62 V. Hold BL and BR at 1.57 V ± half
the swept differential, ramp EN from 0 to 1.62 V in 0.47 ns, and load
DOUT with 27.56 fF. With a 2 ps transient step and mismatch off, the
decision flips between +82 and +83 mV. At +73 and +92 mV (9–10 mV on
either side of that threshold), the internal `dint − dint_bar` reaches
−0.8 VDD and +0.8 VDD respectively, 0.319 and 0.332 ns after EN
crosses 50 %. These times estimate regeneration in the reference latch.
The macro must demonstrate a timely output transition at both signs of
the reserved overdrive in its own loaded bench.

```spice
* 6T read current, one cell, ss / 125 C / VDD = 1.62 V (schematic, no wire RC)
.lib "$PDK_ROOT/sky130A/libs.tech/ngspice/sky130.lib.spice" ss
.temp 125
Vdd vdd 0 1.62
Vwl wl 0 1.62
Vbl bl 0 1.62
Vblb blb 0 1.62
XPGL bl wl q 0 sky130_fd_pr__nfet_01v8 w=0.42 l=0.15
XPDL q qb 0 0 sky130_fd_pr__nfet_01v8 w=0.84 l=0.15
XPUL q qb vdd vdd sky130_fd_pr__pfet_01v8 w=0.42 l=0.15
XPGR blb wl qb 0 sky130_fd_pr__nfet_01v8 w=0.42 l=0.15
XPDR qb q 0 0 sky130_fd_pr__nfet_01v8 w=0.84 l=0.15
XPUR qb q vdd vdd sky130_fd_pr__pfet_01v8 w=0.42 l=0.15
* unselected access device, WL low, its cell node at 0: bitline leakage per tap
Vlk lk 0 1.62
XOFF lk 0 0 0 sky130_fd_pr__nfet_01v8 w=0.42 l=0.15
.nodeset v(q)=0.1 v(qb)=1.62
.control
op
print v(q) v(qb) i(Vbl) i(Vlk)
alter Vbl 1.52
op
print v(q) v(qb) i(Vbl)
.endc
.end
```

### Power evidence

The OpenRAM clock internal-power entries do not isolate read and write
accesses, and AUCOHL's mixed workload does not report separate per-access
energies. The 15 pJ read and 30 pJ full-mask write bounds are design budgets
pending separate standby-subtracted measurements under the spec's
alternating-data workload at condition A.

The 4 KiB, single-port Efabless EF_SRAM_1024x32 specifies 77.566 pJ for an
active read and 69.948 pJ for an active write at TT, 25 °C, 1.80 V and
100 MHz. It has four times this macro's capacity, and the datasheet
leaves the data pattern and idle subtraction unspecified.
[Efabless DC specifications](https://github.com/efabless/EF_SRAM_1024x32/blob/a86a61eb81de4f2511a6c85665e8d5b87d09b6a6/README.md#dc-specifications)

At TT, 25 °C and 1.8 V, the Efabless datasheet also specifies 23.120 nA
(0.02312 µA) with `EN` low and both power switches on. The separate 19 µA
standby entry includes switching inputs. The leakage entry is the relevant
comparison for our deselected macro with static inputs. The datasheet leaves
the stored pattern unspecified. The 5.29 µA figure for the 1 KiB VLSIDA macro is an
analytical value for a **dual-port** 1RW1R with both ports disabled.
[Efabless DC specifications](https://github.com/efabless/EF_SRAM_1024x32/blob/a86a61eb81de4f2511a6c85665e8d5b87d09b6a6/README.md#dc-specifications) · [VLSIDA analytical datasheet](https://github.com/VLSIDA/sky130_sram_macros/blob/965df150c754fe2b3f93a0bd1f9883eb114279b2/sky130_sram_1kbyte_1rw1r_32x256_8/sky130_sram_1kbyte_1rw1r_32x256_8.html)

We retain issue #1's 5 µA typical ceiling for a 100 MHz working memory.
At 1.8 V this allocates 9 µW per powered bank. At the ceiling, the static
energy for one 10 ns idle cycle between accesses is 0.09 pJ, or 0.6 % of
the 15 pJ read budget. An integrator keeping the same bank idle for 1 ms
must budget 9 nJ, about 216 times the 0.0416 nJ implied by Efabless's
specified current. An integrator with less than 9 µW per bank available
for retention needs the post-layout standby measurement, including the
stored pattern and pin levels, to establish whether this macro fits.

### The PDK's SRAM primitives

- **No bitcell primitive.** `sky130_fd_pr` offers `nfet`, `pfet`, capacitors,
  resistors, inductors, diodes and bipolar devices; `sky130_fd_sc_hd` carries
  no SRAM or register-file cell. There is no foundry bitcell to instantiate.
- **SRAM device models without a layout primitive.** The combined ngspice
  library includes SPICE models named as SRAM devices
  (`sky130_fd_pr__special_nfet_latch`, `special_pfet_latch`,
  `special_nfet_pass`), but `sky130_fd_pr` ships no LEF, GDS or magic view
  for them, and OpenRAM's sky130 technology file sizes its foundry cell from
  them (inverter NMOS 0.205 µm, PMOS 0.09 µm, access 0.135 µm at L = 0.15 µm:
  a cell ratio of 1.52 and a pull-up ratio of 0.44) only under a
  non-disclosed rule deck that file keys on an `NDA_PDK_ROOT` variable.
  Devices that small are below the 0.36 µm contacted-transistor width of the
  public logic rules. The foundry cell is therefore not drawable, not
  DRC-checkable and not LVS-checkable with the public PDK, and is not an
  option for this repo.
- **A public "custom cell" that is not a bitcell design.** The same OpenRAM
  technology file ships `sky130_custom_cell`: six standard `nfet_01v8` and
  `pfet_01v8` devices, every one 0.42 µm × 0.15 µm, so cell ratio 1 and
  pull-up ratio 1. It proves that 0.42 × 0.15 µm standard devices are legal
  under the public rules; it is not a sizing to copy, as the sibling record
  below shows (a ratio-1 cell reads 0.131 V at its worst corner).
- **Mismatch.** At the pinned open_pdks revision, each `<corner>_mm`
  section in `sky130.lib.spice` includes `corners/<corner>.spice`. Follow
  its device includes to the corner-specific `__<corner>.pm3.spice` files
  (via `__<corner>.corner.spice` for PMOS). The `vth0` expression in each
  numbered `.model` bin selects a coefficient from the device's
  `__mismatch.corner.spice` file. All five process corners give the same counts.

  | Device | Bins using `vth0_slope` | Bins using `vth0_slope1` |
  |---|---|---|
  | `nfet_01v8` | 176 of 180 at 3.356 mV·µm | Bins 2, 155, 164 and 173 at 7.356 mV·µm |
  | `pfet_01v8` | 72 of 108 at 5.856 mV·µm | 36 at 7.356 mV·µm, including all 24 bins with `lmin` < 0.2 µm and 12 with `lmin` ≥ 0.2 µm |

  A diode-connected 8 × 5 µm NMOS selects bin 2. At `tt_mm`, seed 101,
  25 °C and 1.8 V, its drain-current magnitude is 261.537 µA with the
  default coefficients or with `vth0_slope` set to zero. Setting
  `vth0_slope1` to zero gives 260.921 µA. With the same bias and seed at
  27 °C, the diode-connected 1.26 × 0.15 µm PMOS gives 257.863 µA with
  the defaults or with `vth0_slope` set to zero, and 249.745 µA with
  `vth0_slope1` set to zero.

  The threshold term is one of several local mismatch contributions. The
  0.42 × 0.15 µm NMOS model also draws independent Gaussians for `toxe`
  and `voff`. At 25 °C, `toxe` is 4.148 nm in `tt` and 4.045 and 4.170 nm
  for `tt_mm` seeds 101 and 102. The corresponding `voff` values are
  −0.2075, −0.2119 and −0.2610 V. The PMOS bins used in the sense-pair
  estimates below have nonzero `toxe` and `nfactor` slopes as well.
- **Rules.** The `klt` sky130 deck at the installed build enforces 154 rules
  and lists 347 it does not (among them `difftap.2` to `difftap.11`,
  `nsdm.2` to `nsdm.6`, `poly.3` to `poly.7`, `licon.2`, `licon.4`, the
  `via.3` enclosure rule and every density rule), and reports itself
  unreleased. The open PDK has no SRAM rule set and no SRAM marker layer;
  the array is drawn to the logic rules.

### The sibling's recorded bitcell evidence on this PDK

`2AMLogic/sky130-sram-compiler` has already characterized a logic-rule 6T
cell on the same devices at the same pin (record
`sim/bitcell/records/20261018-040941-91ba071.md`, 45 corners, pull-down
0.84 µm, access 0.42 µm, pull-up 0.42 µm, all L = 0.15 µm: cell ratio 2,
pull-up ratio 0.5). It is the sibling's evidence, not this repo's, and it
predates this spec; it is cited because it characterizes a candidate sizing
for this macro.

| Row | Sibling minimum | Corner | Monte Carlo (60 draws, that corner) |
|---|---:|---|---|
| Read SNM (largest inscribed square) | 0.2637 V | `sf` / 1.62 V / 125 °C | mean 0.2516 V, σ 0.0108 V, 23.2 mean-over-σ |
| Hold SNM | 0.5532 V | `sf` / 1.62 V / 125 °C | mean 0.5421 V, σ 0.0124 V, 43.7 mean-over-σ |
| Write trip (2 ns pulse, VDD/32 ladder) | 0.203 V | `fs` / 1.62 V / 125 °C | not run |

Its binding corners are adopted as this spec's predicted binding corners for
the three stability rows. Its Monte Carlo ran 60 draws at six points with no
negative control and no `klt yield` report, which the sibling record says
itself. There were no write mismatch draws or loaded-driver measurements
for this macro. The data motivate the candidate widths and 2 ns pulse.
Signoff needs this macro's smaller butterfly lobe and lower of the two
loaded write margins on each draw, with passing confidence and control
reports for its own circuits.

### Literature

- Seevinck, List and Lohstroh, "Static-noise margin analysis of MOS SRAM
  cells", IEEE JSSC 1987, doi:10.1109/jssc.1987.1052809: the butterfly-curve
  static noise margin this spec's two SNM rows are defined by.
- Pelgrom, Duinmaijer and Welbers, "Matching properties of MOS transistors",
  IEEE JSSC 1989, doi:10.1109/jssc.1989.572629: the √(W·L) mismatch law the
  PDK model implements, used below for the sense-amplifier bound.
- Calhoun and Chandrakasan, "Static noise margin variation for sub-threshold
  SRAM in 65-nm CMOS", IEEE JSSC 2006, doi:10.1109/jssc.2006.873215: the
  mean-over-σ way of expressing SNM under mismatch, which `klt yield`'s
  sigma-to-spec reports with a confidence interval.
- Guthaus, Stine, Ataei and Chen, "OpenRAM: an open-source memory compiler",
  ICCAD 2016, doi:10.1145/2966986.2980098: the generator behind the
  PDK-shipped macros.

No public source reports a single-port 6T SRAM macro on sky130 with
characterized margins, which is the gap this canary exists to fill and the
reason the rows below are targets and not comparisons.

## Decision

### A. Ratification dispositions, row by row

Each DRAFT row maps to one or more rows of `spec/target-spec.md`. "Carried"
means the DRAFT value is ratified without a numeric change. Rows marked
**new bound** are this record's proposals for values the DRAFT table named
without a number; they are ratified as targets with no "met" claim.

| DRAFT row | Disposition |
|---|---|
| Organization | **Carried** (256 × 32, single port, 4-byte write mask). The physical split, 128 rows × 64 columns with a 2:1 column multiplexer, is added (section B). |
| Supply (`VDD`) | **Revised upper bound**: 1.62–1.95 V with 1.80 V nominal, −40 °C to 125 °C. The draft's 1.98 V point exceeds the device-model range (section C). |
| Clock frequency (`f_MAX`) | **Carried**: ≥ 100 MHz at every corner post-layout; stretch ≥ 180 MHz. The test condition is made explicit (functional suite, condition A). |
| Read / hold / write static noise margin | **Split into three rows**, each carried: > 0 at every corner, ≥ 6σ under mismatch. The grading rule is made explicit (lower confidence bound, per corner). Write margin gains a numeric limit, **new bound**: ≥ 50 mV driver-inclusive. |
| Sense-amplifier differential margin | **Carried** as N ≥ 200 draws with a seeded negative control; the row gains its missing numeric bound, **new bound**: σ ≤ 15 mV at each of the 20 extremes and the typical point. Both signed tails must fit the ±100 mV cap and leave 10 mV of the delivered signal for a timed decision on each polarity. |
| Standby leakage current | **Carried**: ≤ 5 µA at `tt` / 25 °C / 1.8 V; stretch ≤ 2 µA. Standby is defined (`CSB` high, `CLK` static). |
| Integration views | **Carried**: `.lib`, `.lef`, behavioural Verilog, `klt erc` supply specification; the Liberty scope (45 corners, index ranges, constraint tables) is made explicit. |
| Area | **Carried**: ≤ 0.18 mm²; stretch ≤ 0.12 mm²; expressed per bit as well. |
| (not in DRAFT) | **New rows**: Interface; PVT corner set; access time `t_AA` ≤ 5.0 ns (stretch 2.5 ns); setup ≤ 0.50 ns (stretch 0.25 ns); hold ≤ 0.10 ns (stretch ≤ 0 ns); read energy ≤ 15 pJ (stretch 8 pJ); write energy ≤ 30 pJ (stretch 16 pJ); Area-Eff, which includes an `economy-review` verdict of `pass`. |

The issue names the two area rows `AREA` and `AREA-EFF`; they are written
`Area` and `Area-Eff`, the row-name convention `klayout-tools`' canary ingest
reads from a README's `## Target specification (...)` table.

**Derivation of the new bounds**

- **`t_AA` ≤ 5.0 ns, `t_su` ≤ 0.50 ns, `t_h` ≤ 0.10 ns.** At 100 MHz the
  consumer's budget is 10 ns per cycle; the macro may take no more than half
  of it from the rising address-capture edge, leaving 5 ns for logic and
  the clock tree. The bound is checked against a
  [derated estimate at the binding corner](#access-time-at-the-binding-corner).
  The [reference input register](#setup-and-hold-at-the-predicted-binding-corners)
  leaves 0.24 ns of setup budget and 0.13 ns of hold budget at the
  respective predicted binding corners. The specification grades all four
  timing rows at condition A across 45 corners.
- **Write margin ≥ 50 mV.** The sibling specs grade a driver-inclusive
  `V_trip − V_DRV`; `sg13g2-sram` at 1.2 V uses a 25 mV guard band on a
  25 mV grid. At 1.8 V this spec keeps the 25 mV grid and doubles the band
  to two steps. The sibling's recorded write trip never falls below 0.203 V
  against a driver low level near ground, so the bound is a floor against a
  failed or marginal write, not a design point.
- **Sense-amplifier offset.** For two matched, independently varying input
  devices, the estimated standard deviation of their threshold difference is
  `√2 · A_Vt / √(W·L)`. The 2.0 × 0.15 µm and 4.0 × 0.30 µm examples
  select bins 35 and 24 respectively in each device model. Both bins use
  3.356 mV·µm for NMOS and 7.356 mV·µm for PMOS. The smaller pair gives
  8.7 mV (NMOS) or 19.0 mV (PMOS). The larger pair gives 4.3 or 9.5 mV,
  respectively.

  The latch σ budget is 15 mV at each of the 21 graded points, with a 10 mV
  stretch. The ±100 mV cap under a 6σ gate already implies σ ≤ 16.7 mV at
  every extreme for a zero-mean offset (10 mV for the ±60 mV stretch), so a
  15 mV limit applied only at nominal left the extremes, where
  input-referred offset is expected to grow (cold, low `VDD`), without a
  budget of their own. A design therefore needs a nominal σ below 15 mV by
  whatever that growth measures. At the minimum 100 mV input the reserve
  limits offset to ±90 mV. With zero mean and 200 draws the roughly 6.6σ
  point estimate needed for the confidence gate leaves σ ≲ 13.6 mV.
  Mean bias further reduces this allowance on one side. The device-pair
  estimates use the pinned threshold coefficients and do not predict the
  temperature or supply dependence. If the PMOS
  threshold difference appears one-for-one at the latch input, 19.0 mV
  already exceeds the budget. At 9.5 mV the remaining rms allowance
  for independent input-referred terms is `√(15² − 9.5²)` ≈ 11.6 mV,
  or `√(10² − 9.5²)` ≈ 3.1 mV for stretch. Final sizing depends on the
  measured offset distribution of the complete latch. Each polarity must
  deliver at least 100 mV at sense enable at all 45 PVT corners.
  Subtract the 10 mV reserve from each polarity's delivered signal before
  applying the 100 mV cap (60 mV for stretch). Grade the distance from the
  signed mean to each resulting endpoint with the per-corner confidence gate.
- **Sense-amplifier input level, 100 mV.** See
  [the estimate at the binding corner](#the-100-mv-sense-differential-at-the-binding-corner).
- **Read energy ≤ 15 pJ, write energy ≤ 30 pJ.** Assume 65 fF per bitline
  (128 contacted drains at about 0.35 fF each plus wire capacitance) and
  1.8 V precharge. Restoring one line after a droop ΔV draws approximately
  `C_BL × VDD × ΔV` from the rail. With all four bytes enabled the mux
  drives one line low in each of 32 selected pairs. Their full-swing
  recharge costs about **6.74 pJ**. The 32 other cells on the asserted
  word line see precharged, half-selected pairs. Their recharge adds
  `32 × C_BL × VDD × ΔV_half`, about **0.37 pJ** if one line per pair
  droops by 100 mV. Actual half-select droop depends on the write pulse
  and precharge control.

  On a read, one line in each of 64 pairs develops a signal. A 100 mV
  swing on all 64 costs about **0.75 pJ** to restore. At condition A,
  complementary reads charge an average of 16 external loads per cycle,
  another **1.43 pJ**. Writes hold `DOUT`.

  The rest of each ceiling is allocated below, so that every contributor to
  the rail integral has a budget. An allocation `E` corresponds to a switched
  capacitance `E / VDD²` (1 pJ ≈ 0.31 pF at 1.8 V). The bitline, half-select
  and load lines are the estimates above. The word-line and cell lines are
  rough estimates, and the decoder, sense, driver and control lines are
  planning allocations with no circuit behind them.

  | Contributor | Read (pJ) | Write (pJ) | Basis |
  |---|---:|---:|---|
  | Selected bitline restore | 0.75 | 6.74 | estimate above |
  | Half-selected bitlines | in the line above | 0.37 | estimate above (read: all 64 pairs) |
  | External `DOUT` load | 1.43 | 0 | estimate above |
  | Word line | 0.50 | 0.50 | about 0.15 pF: 128 pass gates and the wire across 64 columns |
  | Cell nodes | 0.10 | 0.20 | write: 32 cells flip both storage nodes, a few fF each |
  | Address decoder and word-line driver chain | 2.50 | 2.50 | allocation, about 0.77 pF |
  | Sense amplifiers, enable and output latches | 2.50 | 0 | allocation, about 24 fF per bit |
  | Write drivers, column select and data buffering | 0 | 6.00 | allocation, about 58 fF per bit |
  | Clock, input capture, precharge control and self-timing | 4.00 | 6.00 | allocation, write includes `DIN` and `WMASK` capture |
  | Unallocated reserve | 3.22 | 7.69 | includes short-circuit current and estimate error |
  | **Total, the row's ceiling** | **15.00** | **30.00** | |

  Only the totals are graded. The split is a design budget: a measurement
  records the total per access and may move energy between lines without a
  new record. Both ceilings remain unmeasured until separate read, write and
  idle measurements exist.
- **Area-Eff.** See "Area-efficiency calibration" below. The row carries the
  `AREA-EFF` convention's judgment layer, an `economy-review` verdict of
  `pass`, because the numeric bounds alone cannot tell a needed gap from a
  wasted one.
- **Statistical grading.** The DRAFT table's "6σ yield positive" is read as
  `klt yield`'s `target_sigma: 6` with `target_sigma_scope: "per_corner"`:
  the lower bound of the 95 % confidence interval of sigma-to-spec must
  reach 6 at every statistical corner. At 200 draws a point estimate of
  exactly 6.0σ gives a lower bound of 5.4σ (Bissell's interval), and a lower
  bound of 6 needs about 6.6σ, so the floor sample count is a floor and the
  campaign raises it when the data asks. No numeric yield per array is
  ratified. For scale only: 6σ per bit at a normal tail is about 2 × 10⁻⁹
  per bit, about 1.6 × 10⁻⁵ per 8,192-bit array if bits failed
  independently, which they do not; the 6σ row is the requirement and this
  sentence is not a yield claim.

### B. Topology selection

| Decision | Choice | Why |
|---|---|---|
| Bitcell | 6T, single port, custom-drawn from `sky130_fd_pr__nfet_01v8` and `sky130_fd_pr__pfet_01v8`, drawn to the logic design rules | The only drawable, DRC-checkable, LVS-checkable cell on the public PDK (see "The PDK's SRAM primitives"). The compiler repo made the same choice; a shared bitcell is what makes this macro the compiler's reference instance. |
| Bitcell ratios | Start characterization at W = 0.84 / 0.42 / 0.42 µm for pull-down / access / pull-up, all L = 0.15 µm. These candidate dimensions give pull-down/access = 2 and pull-up/pull-down = 0.5. | The sibling record shows a ratio-2 cell holds 0.26 V read SNM at its worst corner where a ratio-1 cell holds 0.13 V. The exact widths are ratified by a later decision record once this repo's own characterization exists. |
| Array organization | One bank, 128 rows × 64 columns. For each of 32 data bits, `ADDR[7]` connects one of two complete BL/BLB pairs to its driver and sense amplifier. | Each bitline sees 128 cell taps instead of 256, halving the cell contribution to its capacitance. The wire, mux and periphery contribute additional loading. The 128 word lines each drive 64 cells, twice the load in cell taps per word line. The aspect ratio fits the periphery's pitch. Extraction determines the net bitline and word-line load. Read disturb depends on the access and pull-down currents, and the mux's series resistance enters the loaded write-margin bench. Verify both mux paths in the sized array as specified in the [organization and interface row](../target-spec.md#organization-and-interface). |
| Sense amplifier | Latch type with precharged inputs, one per bit | The conventional choice for a 6T single-port array at 1.8 V; its offset is the statistical row. |
| Write path | Write driver per bit, bitlines precharged to `VDD` | Standard for 6T; the write-margin row is defined against it. |
| Timing control | Self-timed, word-line pulse never shorter than 2.0 ns | The control's design (replica column or delay line) is left to the periphery issue; the spec fixes only the external contract, the minimum pulse and the row's energy. |
| Clock convention | A read starts on the rising `CLK` edge that samples its address. `DOUT` is valid within `t_AA` of that edge. | The same `rising_edge` drives the behavioural model and the Liberty read arc. The [A/B read and masked-write sequence](../target-spec.md#organization-and-interface) specifies the edge-by-edge behavior. |
| `DOUT` behaviour | Held from a read until the next read; unchanged by writes and deselected cycles | The `gf180-sram` contract. The public macro's model leaves `dout` undefined after a write; holding the last read value costs nothing and is what a consumer wants. |

The alternative `256 × 32` without a multiplexer is the fallback if the
write margin cannot be met through the multiplexer; it is a decision record
away, not a spec change, because the external organization does not move.

### C. PDK device and metal choices

- **Devices**: `sky130_fd_pr__nfet_01v8` and `sky130_fd_pr__pfet_01v8`
  everywhere, L = 0.15 µm in the bitcell. No `special_*` SRAM device, no
  3.3 V or 5 V device, no low-, medium- or high-threshold flavour. A second
  device flavour would need its own decision record.
- **Model voltage range**: SkyWater lists a 1.95 V magnitude ceiling for
  both `VGS` and `VDS` of the [1.8 V NMOS][nfet-range] and
  [1.8 V PMOS][pfet-range]. A conducting storage transistor can see
  `|VGS| = VDD` in a settled state. Use 1.95 V for the high rail in both
  signoff matrices and check the model's terminal limits during transient
  operation. Reconsidering the original 1.98 V target requires model
  qualification.
- **Rules**: the logic rules of `sky130_fd_pr`, as the `klt` sky130 deck
  enforces them and as the native PDK deck checks them. No `areaid.core`
  SRAM marker on the array: the marker would relax rules this repo wants
  checked, which is the compiler repo's recorded finding.
- **Metals**: `li1` and `met1` inside the bitcell (bitlines vertical on
  `met1`, cell-internal nodes on `li1`); word lines on `poly` in the cell
  and on `met2` where they leave it; periphery on `met1` to `met3`; the
  power ring and the global word-line trunk on `met4` and `met5`; macro
  signal pins on `met4` and power pins on `met4` and `met5`, as the
  PDK-shipped macro's LEF places them. Only layers the `klt` deck's enforced
  rules cover are used, so every drawn width and space is checked.
- **Mismatch sections**: the `tt_mm`, `ss_mm`, `ff_mm`, `sf_mm`, `fs_mm`
  sections, mismatch on and process variation off, so the deterministic and
  the statistical evidence are separable.

[nfet-range]: https://github.com/google/skywater-pdk/blob/7198cf6/docs/rules/device-details/nfet_01v8/index.rst
[pfet-range]: https://github.com/google/skywater-pdk/blob/7198cf6/docs/rules/device-details/pfet_01v8/index.rst

### D. Corner matrices

- **45 PVT corners**: five process corners × three temperatures × three
  supplies (1.62 V, 1.80 V, 1.95 V), fully crossed. The draft's temperature
  range is carried. `gf180-sram` runs three process corners (27 points) and `sg13g2-sram`
  runs five (45 points) because the two skew corners move read stability and
  writability in opposite directions. The sibling's record confirms it on
  this PDK: its read-SNM minimum sits on `sf` and its write-trip minimum on
  `fs`. Five it is. 25 °C is the typical temperature (the PDK's Liberty
  nominal, the public macros' characterization temperature, the SRAM
  siblings' point, and the DRAFT row's own condition).
- **20 statistical corners**: five process corners × {−40 °C, 125 °C} ×
  {1.62 V, 1.95 V}. Also run nominal TT as a reference for the three
  bitcell rows and a graded 21st point for both sense-offset tails and σ. The
  sibling ran Monte Carlo at the hot corner only because its deterministic
  minima were all there; this spec sweeps both extremes so the statistical
  minimum is not assumed to sit where the deterministic one does.
- **N ≥ 200 draws per corner**, carried from the DRAFT table, with the
  sample size raised until `klt yield` reports `sufficient`.

### E. Sibling decisions: adopt or keep

`CLAUDE.md` names `gf180-sram` and `sg13g2-sram` as the methodology to reuse.
`gf180-sram` is the fleet's master for the PDK-independent half, and
`sg13g2-sram` is its port; this repo takes from them by pinned reference
when the first harness change lands, not by copying.

| Item | Decision | Source |
|---|---|---|
| Margin definitions: hold SNM and read SNM as the smaller of the two butterfly lobes’ inscribed-square sides; write margin as `V_trip − V_DRV` | **Adopt** | both |
| Write pulse for the bitcell write-margin bench | **Keep 2 ns** (gf180-sram's value; the sibling's sky130 record used it too; `sg13g2-sram`'s 1 ns is for 1.2 V) | `gf180-sram` |
| Write-margin guard band | **Adopt the 25 mV grid, double the band to 50 mV** for the 1.8 V supply | `sg13g2-sram` |
| Statistical treatment (Monte Carlo with seed, count, negative control, `klt yield`, combined with the corner matrix) | **Adopt** | both |
| Numeric yield target | **Keep "none"**: 6σ per the DRAFT table, graded as sigma-to-spec; no yield percentage | `gf180-sram` |
| Evidence record tree (`sim/<experiment>/records/`, `mc/` with samples, raw logs and yield reports) | **Adopt** the convention | `gf180-sram` |
| Pin names and polarities | **Keep this repo's** (`CLK CSB WEB WMASK ADDR DIN DOUT`, byte-wide active-high mask), from the DRAFT table, issue #1 and the public macro; `gf180-sram`'s `CEN GWEN WEN[31:0]` per-bit mask is not adopted | this repo |
| Read latency and `DOUT` hold behaviour | **Adopt** `gf180-sram`'s contract | `gf180-sram` |
| Physical array split | **Keep this repo's** 128 × 64 with 2:1 (the compiler's mux range includes 2) | this repo |
| Interface and views checks (LEF, Liberty and Verilog agree on pins) | **Adopt** the method when the views land | both |
| Liberty clock-edge convention | **Keep** `sky130_fd_sc_hd`'s rising-edge convention | this PDK |
| Timing limits: `t_AA`, `t_su`, `t_h` | **Depart**: absolute limits at all 45 corners, see below | this repo |

**Departure on the timing rows.** `gf180-sram`
[`spec/sram.md`](https://github.com/2AMLogic/gf180-sram/blob/e84795e51d64fe18a9fa6aace2f0a29b5320daf7/spec/sram.md)
records access time with no pass threshold. `sg13g2-sram` has an
[access-time record](https://github.com/2AMLogic/sg13g2-sram/blob/58b16c46d1c9d6c5ca8b6cc9da4c0fa871efc8f8/spec/access-time-target-decision.md)
that grades one typical point against the shipped comparison macro's typical
clock-to-Q, records every other corner, and states that it invents no
absolute figure. That record's status line reads `Proposed` at the cited
revision. Neither sibling spec, at the cited revisions, sets a setup or hold
limit.

This record sets absolute `t_AA`, `t_su` and `t_h` limits instead. The
sibling approach needs a comparison macro characterized at a matched point.
The sky130 public macros are dual-port, launch reads on the falling edge and
publish no entry at condition A's slew
([timing reference](#timing-on-a-common-reference)), so a ratio against them
would have no matched basis. Issue #1 asks for numeric timing rows, and the
limits come from the consumer's cycle budget at 100 MHz. They are therefore
**allocations, not comparisons**: meeting them shows no parity with another
macro, and nothing measured yet shows that they are achievable. A miss is an
open result, and the limit changes only through a new decision record.

### F. Boundary with `2AMLogic/sky130-sram-compiler`

- The **compiler** owns the generator: any word count and bit width in its
  range, column multiplexing of 1, 2, 4 and 8, pitch-matched periphery
  generated per size, and the control logic's RTL flow. This repo does not
  generate.
- **This repo** owns one fixed instance, 256 words × 32 bits, carried to
  transistor-level sign-off: bitcell margins across PVT and mismatch,
  full-array post-layout timing, DRC and LVS on the complete array, and the
  four integration views, each with its own recorded evidence.
- The two share the **bitcell device choice and rules** (logic-rule 6T on
  the 1.8 V devices) so that this macro can serve as the compiler's reference
  instance; they do not share schematic or layout files until a later
  decision pins one from the other.
- Where this macro's measured results exist, the compiler may cite them as
  the 256 × 32 reference; where the compiler's recorded bitcell evidence
  exists, this repo may cite it as comparison, as above, and never as its
  own evidence.

### Area-efficiency calibration

The `AREA-EFF` convention backs its bounds on `klt economy`'s fields. Run
on the PDK-shipped 1 kB macro (GDS sha256
`1424784045e30874cbef7669518cfa1eece6259407bdc39d8a807476416be439`,
`klt` `0.10.6.dev29+gbc7d44747585`, KLayout 0.30.14), the installed tool
reports `utilization` 1.0, `whitespace_fraction` 0.0 and no empty region:
it counts the macro's top-level boundary rectangle and its blanket well and
implant layers as drawn content, so for a macro that carries them the
utilization and empty-region fields carry no information. This is a tool
gap, filed at `2AMLogic/klayout-tools` as
[#9940](https://github.com/2AMLogic/klayout-tools/issues/9940) per the
friction protocol (described generically: a block that carries a
full-bounding-box boundary or blanket well layer saturates the utilization
and empty-region metrics).

The spec therefore defines the `Area-Eff` metrics on a declared content
layer set, `diff`, `tap`, `poly`, `li1` and `met1` through `met5`,
including metal used for supply routing. The public GDS above has no
`met5.drawing` shapes. In KLayout 0.30.14, recursively union the drawing
shapes of the top cell on 65/20, 65/44 and 66/20 through 72/20. Subtract
the merged union from the top-cell bounding box and take the largest
merged polygon of the difference, counting its holes as excluded area.
The content union covers 79,719.45 µm² of 190,712.55 µm² (**0.418**).
Dead margin is 0 µm on all four edges. The largest connected empty region
is 21,548.47 µm² (**11.30 %**). The proposed < 10 % limit is tighter
than this reference. The `areaid.core` boundary covers 54,720 µm², 28.7 %
of the macro. Set the utilization floor to **0.418**, the measured
content-to-box ratio rounded to three decimals. The reference uses the
same layer set and denominator. This block has no measured layout to
support a lower floor. Grade the unrounded layout ratio against 0.418.
The stretch remains 0.45. The dead-margin bound of 2.0 µm and the tightness
requirement are met by the public macro at zero and are set so that a
power ring, not empty silicon, reaches the bounding box.

## Alternatives considered

- **Use the PDK-shipped OpenRAM macro instead of designing one.** Rejected:
  it is a dual-port 8T macro characterized at one corner, marked
  `dont_use` in its own Liberty, and it leaves this repo with nothing to
  verify, which is the product. It stays the comparison point.
- **Instantiate the foundry (Cypress) bitcell from the SPICE models.**
  Rejected: its layout is not in the public PDK and its devices are below
  the public logic rules, so a macro built on it could not be DRC-checked,
  LVS-checked or fabricated from this repo's own layout.
- **Adopt OpenRAM's public `sky130_custom_cell` sizing.** Rejected as a
  design: every device 0.42 × 0.15 µm gives a cell ratio of 1, and the
  sibling's exploration measured 0.131 V read SNM at the worst corner for
  that ratio against 0.264 V for a ratio of 2.
- **Fix the bitcell widths in this record.** Rejected: this repo has no
  characterization of its own yet, and a size ratified before measurement
  would be a guess with a ratification stamp. The spec constrains the
  outcome (the three stability rows and the rules) and a later record fixes
  the widths against this repo's own evidence.
- **A 256 × 32 array with no column multiplexer.** Not chosen: a 256-cell
  bitline doubles the cell-tap contribution to bitline capacitance (total
  loading is left to extraction), the 256 word lines double
  the decoder's fan-out, and a 32-column core is too narrow for the
  periphery that must sit beside it. Kept as the fallback.
- **A 64 × 128 array with a 4:1 multiplexer** (`gf180-sram`'s split). Not
  chosen: at 100 MHz the shorter bitline buys nothing the spec needs, and a
  4:1 multiplexer puts more resistance in the write path than the
  driver-inclusive write margin should pay for.
- **Dual-port 8T, matching the public macro.** Rejected: out of scope by
  `README.md`; the single-port 6T cell is the harder verification problem
  and the one the compiler needs characterized.
- **A single worst PVT corner for the Monte Carlo.** Rejected for the
  statistical matrix: the deterministic minimum and the statistical minimum
  of a row can sit at different points, and the deterministic sweep cannot
  show where the statistical one is. The 20-point extremes set costs 20 ×
  200 bitcell simulations per row, which the batch fleet runs in minutes.
- **Grade 6σ on the point estimate.** Rejected: `klt yield` gates a
  `target_sigma` on the lower confidence bound, and a spec graded on the
  point estimate would pass rows the evidence tool reports as failing.
- **Three process corners (27 points), as `gf180-sram`.** Rejected: on this
  PDK the sibling's own record puts the read-SNM minimum on one skew corner
  and the write-trip minimum on the other.
- **Typical temperature.** Use 25 °C for the harness PVT grid and nominal
  mismatch run. It matches the PDK's Liberty nominal, the comparison macros,
  the sibling SRAM specs and the leakage row.
- **Gate the energy rows as "recorded, no threshold"**, as both sibling
  specs do for power. Not chosen: issue #1 asks for active-energy rows and
  the DRAFT table already gates leakage. The bounds are labelled as the
  least anchored in the spec so a reviewer can weigh them.
- **Set the area ceiling to 0.1073 mm².** The single-port benchmark makes
  that a useful footprint reference. The 0.18 mm² ceiling and 0.12 mm²
  stretch leave room for the logic-rule implementation and physical
  signoff, as described in [the area comparison](#single-port-area-benchmark).

## Spec lines affected

[`spec/target-spec.md`](../target-spec.md), in full: it is created by this
record and every one of its 18 rows is decided here. In `README.md`: the
`## Target specification (...)` heading loses its `DRAFT` marker and its
table becomes a row-for-row copy of the spec's summary table; the
"takes this target spec through review" paragraph becomes the ratification
route; the `Status` block's `Design stage: spec` token does not move, since
nothing has been designed. `spec/README.md` indexes the two files. The behavioural
view exercises the pin and read-timing convention. The simulation config
sets the nominal PVT and mismatch temperature to 25 °C and pins the PDK
revision and ngspice floor tested with the harness.

## Consequences

- **Every later verdict has a spec to be graded against**, and the
  no-relaxation rule now bites: a row that the design cannot meet is closed
  by changing the design or by a new decision record, never by editing this
  table against a failing result.
- **The bitcell characterization issue has a fixed target**: the three
  stability rows at 45 corners and 20 statistical corners, with the
  predicted binding corners named, so the first sweep either confirms them
  or records where the minima really are.
- **Statistical coverage** requires a DUT bench for each of the four rows
  and all five `*_mm` sections. The existing `tt_mm` harness smoke test
  exercises seed handling on a transistor fixture. The macro campaigns
  remain open in the [T1 tracker](https://github.com/2AMLogic/sky130-sram/issues/4).
- **Full-array extraction becomes a requirement**, not an option: the
  post-layout rows accept nothing less than the modeling boundary allows,
  so the layout and extraction flow must handle 8,192 cells from its first
  sign-off run.
- **The 45-corner Liberty set is 45 characterization runs**, each across
  seven transitions and four loads, plus constraint tables; the Liberty
  issue inherits that cost.
- **Two bounds are known to be weakly anchored** (read and write energy,
  and the sense-amplifier offset's 100 mV reference). They bind until a
  measured value exists; a reviewer who disagrees with them should say so
  now, because later they cost a decision record.
- **The tool gap in `klt economy`** means the `Area-Eff` row is checked by
  this repo's harness rather than by the shared tool until the gap closes,
  so its figures carry their method in every record.
- **The boundary with the compiler is now written down**, so a reader of
  either repo can tell which one owns a given question.

## Revision of 2026-12-24: EE findings F1 to F6

The [EE review](https://github.com/2AMLogic/sky130-sram/pull/11#issuecomment-7918340150)
of revision `21fc0a2` requested changes. No numeric timing, energy or margin
limit is raised or removed.

| Finding | Change | Effect on the bound |
|---|---|---|
| F1 slew convention | Condition A's 0.282 ns is now a 20 %–80 % transition, the convention of the library the index comes from, and the Liberty views use the same thresholds | Test condition changed; numbers unchanged. Input edges are 1.33 times slower than the former 10 %–90 % reading of a linear ramp. **It may be looser for `t_su` and `t_h`**: see below |
| F2 `t_AA` derating | [Derated estimate](#access-time-at-the-binding-corner) recorded at the binding corner | Unchanged |
| F3 sibling departure | Recorded in [section E](#e-sibling-decisions-adopt-or-keep) | Unchanged |
| F4 sense offset budget | σ ≤ 15 mV (stretch 10 mV) graded at all 21 points instead of nominal only | **Tighter** |
| F5 evidence statement | "No row is measured" restored; verdicts at `d5c5610` dated and limited to that revision | No bound |
| F6 energy rows | Both ceilings [itemized](#a-ratification-dispositions-row-by-row) | Unchanged |

On F1: a slower edge is expected to make the delay measurements (`t_AA`,
`f_MAX`) no easier. Setup and hold depend on the difference between the data
and clock paths, both now driven by the slower edge, so their measured values
can move either way, and no circuit exists to say which. A `t_su` or `t_h`
result could therefore pass under this condition and fail under the former
one. The reason for accepting that is consistency: 0.282 ns is a 20 %–80 %
index in `sky130_fd_sc_hd`, this macro's Liberty tables are indexed on that
grid, and a table measured with a different edge than its index states would
be wrong for the consumer.

The `sg13g2-sram` access-time record cited for F3 reads `Proposed`, not
ratified, at the revision linked in section E.

## Revision of 2026-12-25: EE findings on revision `6c99353`

The [EE review](https://github.com/2AMLogic/sky130-sram/pull/11#issuecomment-8036238094)
of revision `6c99353` requested changes on two points.

| Finding | Change | Effect on the bound |
|---|---|---|
| F1 100 mV sense differential | [Estimated at `ss` / 125 °C / 1.62 V](#the-100-mv-sense-differential-at-the-binding-corner) from the 65 fF bitline figure and a simulated cell current | Unchanged: the level is reachable there, so it is not marked provisional |
| F2 `Area-Eff` judgment layer | `economy-review` verdict `pass` added to the row and to signoff item 5 | **Tighter** |

## Revision of 2026-12-28

The [EE review of `cfd3946`](https://github.com/2AMLogic/sky130-sram/pull/11#issuecomment-8070559887)
identified three gaps. F1 reserves 10 mV beyond each signed offset tail
and requires a timed decision at that overdrive. F2 supplies setup and hold
estimates at their respective binding corners. F3 raises the utilization
floor from 0.35 to the comparable layout's measured 0.418.

## Open items

This record deliberately does not decide:

- **the bitcell widths** (cell ratio and pull-up ratio), which the
  stability rows constrain and a later record ratifies against this repo's
  own characterization;
- **the sense-amplifier, write-driver, precharge and timing-control
  schematics and sizes**;
- **the array's word-line and bitline wire RC**, which the first extraction
  measures and which may move the write margin or the energy rows' binding
  corners;
- **the native-deck DRC cross-check**: which of the 347 rules the curated
  deck leaves unchecked actually bind on a dense array;
- **current-factor mismatch**, which the pinned models do not carry.
  Adding an assumed term requires a decision record. Every Monte Carlo
  record names the multi-parameter mismatch library section selected by
  its simulation deck.
- **the `klt economy` saturation** on layouts that carry a boundary
  rectangle, filed as `2AMLogic/klayout-tools#9940`;
- **the energy bounds and the 100 mV sense reference**, to be revisited
  against the first measured values;
- **whether this repo's bitcell is pinned from the compiler repo's or
  drawn independently to the same device and rule choice**, which the
  bitcell issue decides and records.
