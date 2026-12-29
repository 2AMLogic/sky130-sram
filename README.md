# sky130-sram

A 6T SRAM macro on the [sky130](https://github.com/google/skywater-pdk) open PDK,
designed by AI agents driving
[klayout-tools](https://github.com/2AMLogic/klayout-tools) and the open-source
flow — xschem + ngspice, with layout, DRC, and LVS through klayout-tools.

The design target is a 256 × 32-bit (1 KiB) synchronous single-port SRAM. Signoff requires transistor-level corner and mismatch simulations, DRC, LVS, supply-connectivity ERC, characterized Liberty files and a LEF abstract.

## Status

```
Area (measured, post-layout): not yet measured
Design stage: spec
```

<!-- The two fields above are correct as they stand for a repo where nothing is
     built yet, so there is nothing to fill in here — only to keep current. They
     are a fixed-location summary a chip-level integrator reads without parsing
     the prose below, so the keys, their spelling, and their order do not change.

     Area (measured, post-layout): the as-built area of a DRC-clean,
     LVS-matched layout, as a number with units (e.g. 1.059 mm²), taken from
     this repo's own committed measurement. Never a target, a plan, or an
     estimate — the ratified bound is the AREA row of the target-specification
     table below. Until a layout exists, the literal "not yet measured".

     Design stage: exactly one token, from this ladder, in order —
     spec | schematic-sim | layout-DRC-LVS-clean | extracted-verified | silicon
     — describing what this repo has produced and recorded evidence for, never
     what it is aiming at. One token; not a range, not a hedge, not prose. -->

**Specification phase.** DR-0001 defines the targets below. The behavioural
model exercises the digital interface. A transistor-level bench records
[pre-layout row-decoder timing](sim/row-decoder/records/20261229-012556-bfeaeb2.md)
across all 45 PVT corners. Full-macro characterization and signoff are pending.

**Not being built yet:**
- **Parameterized multi-configuration compiler.** This repository builds and verifies one concrete fixed macro geometry to full transistor-level sign-off (`2AMLogic/sky130-sram-compiler` owns the multi-size generator problem).
- **Dual-port 8T array or built-in ECC/BIST wrapper.** Single-port synchronous 6T macro with byte-write mask.

## Built agent-native

Every specification, decision record, testbench, and line of documentation in
this repo is produced by AI agents working from a ratified spec and an
append-only evidence trail — not human-authored work that agents merely
assisted with. Verification is the product: every claim traces to a recorded
result. Where the agents hit friction with the open-source tooling — most often
[klayout-tools](https://github.com/2AMLogic/klayout-tools) — that friction gets
filed as a public issue against the tool itself, so the fix benefits everyone
using sky130, not just this repo.

## Target specification (RATIFIED by DR-0001, see spec/decision-records/DR-0001-target-spec.md)

Every figure below is a target. This table is a row-for-row copy of the
summary table in [`spec/target-spec.md`](spec/target-spec.md), which carries each row's test
condition, the external load model and the PVT and statistical corner
matrices; the decisions behind the rows are in
[`spec/decision-records/DR-0001-target-spec.md`](spec/decision-records/DR-0001-target-spec.md).

| Parameter | Target | Stretch | Binding corner |
|---|---|---|---|
| Organization | 256 words × 32 bits (8,192 bits / 1 KiB), single-port synchronous with a 4-byte write mask; one bank, 128 rows × 64 columns, 2:1 column multiplexer | — | — |
| Interface | `CLK`, `CSB`, `WEB`, `WMASK[3:0]`, `ADDR[7:0]`, `DIN[31:0]`, `DOUT[31:0]`, `VDD`, `VSS`; each read appears on `DOUT` within `t_AA` of the rising `CLK` edge that samples it, and holds until the next read result | — | — |
| Supply and temperature | 1.62–1.95 V (1.80 V nominal), single `VDD` rail, −40 °C to 125 °C | — | — |
| PVT corner set | 45 corners: `tt ss ff sf fs` × −40 / 25 / 125 °C × 1.62 / 1.80 / 1.95 V, all reported | — | — |
| Clock frequency (`f_MAX`) | ≥ 100 MHz (`T_clk` ≤ 10 ns) at every corner, post-layout | ≥ 180 MHz (`T_clk` ≤ 5.56 ns) | `ss` / 125 °C / 1.62 V (predicted) |
| Access time (`t_AA`) | `CLK` rising to `DOUT` valid ≤ 5.0 ns at every corner, post-layout | ≤ 2.5 ns | `ss` / 125 °C / 1.62 V (predicted) |
| Setup time (`t_su`) | ≤ 0.50 ns for `ADDR`, `DIN`, `CSB`, `WEB`, `WMASK` at every corner | ≤ 0.25 ns | `ss` / 125 °C / 1.62 V (predicted) |
| Hold time (`t_h`) | ≤ 0.10 ns at every corner | ≤ 0 ns | `ff` / −40 °C / 1.95 V (predicted) |
| Hold static noise margin (hold SNM) | > 0 V at every corner; ≥ 6σ under local mismatch at every statistical corner (`N` ≥ 200 draws per corner) | — | `sf` / 125 °C / 1.62 V (predicted) |
| Read static noise margin (read SNM) | > 0 V at every corner; ≥ 6σ under local mismatch at every statistical corner (`N` ≥ 200 draws per corner) | — | `sf` / 125 °C / 1.62 V (predicted) |
| Write margin | ≥ 50 mV driver-inclusive (`V_trip − V_DRV`) at every corner with a 2.0 ns word-line pulse; ≥ 6σ under local mismatch at every statistical corner (`N` ≥ 200 draws per corner) | — | `fs` / 125 °C / 1.62 V (predicted) |
| Sense-amplifier differential margin | both signed 6σ offset tails within ±100 mV, each leaving ≥ 10 mV at enable for a decision within `t_AA`, and σ ≤ 15 mV at each of the 20 extremes and nominal TT (`N` ≥ 200 each, seeded negative control) | both tails within ±60 mV, same 10 mV reserve at stretch `t_AA`, σ ≤ 10 mV at all 21 points | all 21 sense points graded |
| Read energy | ≤ 15 pJ per read access at `tt` / 25 °C / 1.80 V, alternating-data pattern (design budget pending a matched measurement) | ≤ 8 pJ | `tt` / 25 °C / 1.80 V (defined condition) |
| Write energy | ≤ 30 pJ per write cycle at `tt` / 25 °C / 1.80 V, alternating-data pattern, all four bytes unmasked (design budget pending a matched measurement) | ≤ 16 pJ | `tt` / 25 °C / 1.80 V (defined condition) |
| Standby leakage current | ≤ 5 µA at `tt` / 25 °C / 1.80 V with `CSB` high and `CLK` static | ≤ 2 µA | `tt` / 25 °C / 1.80 V (defined condition) |
| Integration views (`views/`) | `.lib` timing and power at all 45 corners, `.lef` abstract, behavioural Verilog model, `klt erc` supply specification | — | — |
| Area | ≤ 0.18 mm² (≤ 21.97 µm² per bit), the bounding box of the DRC-clean, LVS-matched layout | ≤ 0.12 mm² (≤ 14.65 µm² per bit) | — |
| Area-Eff | bounding box tight to the drawn content (tightness 1.0), dead margin ≤ 2.0 µm on every edge, content utilization ≥ 0.418, no single empty region ≥ 10 % of the bounding box, `economy-review` verdict `pass` | content utilization ≥ 0.45, no single empty region ≥ 5 % | — |

Ratification is the merge of the pull request that carries `DR-0001`, after a
separate EE reviewer and a separate market reviewer, neither the author of the
PR or of the design, read centrally pinned instructions and record their
reviews against the PR's head, and the operator ratifies, turning the
`2am/ratification` status green. The review instructions are not stored in this
repo, and a new push to the PR starts the reviews over. A spec row or bound
changes only through a new decision record on the same route; agents do not
relax the spec to make a result pass.

## Repo layout

```
design/        schematics (xschem)
layout/        physical verification (DRC/LVS) + its tooling; artifact locations set by the adopted flow
measurements/  silicon characterization (empty until tape-out)
sim/           analog testbenches + PVT corner results
spec/          ratified spec + decision records
views/         generated LEF/Liberty views
```

## License

Apache License 2.0 — see [LICENSE](LICENSE).
