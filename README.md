# sky130-sram

A 6T SRAM macro on the [sky130](https://github.com/google/skywater-pdk) open PDK,
designed by AI agents driving
[klayout-tools](https://github.com/2AMLogic/klayout-tools) and the open-source
flow — xschem + ngspice, with layout, DRC, and LVS through klayout-tools.

It provides a synchronous single-port static RAM macro on `sky130` (256 × 32-bit, 1 KiB baseline) verified end-to-end with transistor-level corner/mismatch SPICE, DRC/LVS, structural power-delivery ERC, and generated `.lib`/`.lef` views.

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

**Just opened, specification phase.** Nothing is designed yet, nothing has been
taped out, and nothing has been measured.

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

## Target specification (DRAFT — engineering to ratify, see issue #1)

| Parameter | Target | Stretch |
|---|---|---|
| Organization | 256 words × 32 bits (8,192 bits / 1 KiB), single-port synchronous with 4-byte write mask | — |
| Supply (`VDD`) | 1.8 V ± 10% across `-40 °C` to `125 °C` | — |
| Clock frequency (`f_MAX`, all PVT corners) | ≥ 100 MHz (`T_clk ≤ 10 ns`) post-layout | ≥ 180 MHz |
| Read / hold / write static noise margin | 6σ yield positive across local mismatch Monte Carlo at worst PVT corner | — |
| Sense-amplifier differential margin | Verified across `N ≥ 200` local mismatch draws with seeded negative control | — |
| Standby leakage current (`tt`, 25 °C, 1.8 V) | ≤ 5 µA | ≤ 2 µA |
| Integration views (`views/`) | `.lib` timing/power, `.lef` abstract, behavioural Verilog model, and `klt erc` supply spec | — |
| Area | ≤ 0.18 mm² | ≤ 0.12 mm² |

Issue #1 takes this target spec through review. A separate EE reviewer and a
separate market reviewer, neither the author of the PR or of the design, read centrally pinned
instructions and record their reviews against the PR's current head; the
operator then ratifies, and the `2am/ratification` status turns green. The
review instructions are not stored in this repo, and a new push to the PR
starts the reviews over.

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
