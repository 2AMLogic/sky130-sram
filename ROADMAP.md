# Roadmap

sky130-sram exists to produce one fixed-geometry macro: a 256-word × 32-bit
(1 KiB) single-port synchronous 6T SRAM with a 4-byte write mask on the open
sky130 PDK, designed and verified by AI agents with the open-source flow
(xschem, ngspice, klayout-tools). The deliverable is that macro verified end to
end against a ratified target spec, with transistor-level corner and mismatch
SPICE, DRC/LVS, structural power-delivery ERC and generated `.lib`/`.lef`
views, where every claim traces to a recorded result
([`README.md`](README.md)). The measure of progress is the 11-item T1
(sim-validated) checklist tracked in #4, and the repository is also a canary:
tool friction met on the way is filed against klayout-tools
([`CLAUDE.md`](CLAUDE.md)).

Status as of 2026-12-21, `main` @ `eb59c88`. This file orders the work. It is
not evidence and it sets no bound: the spec of record will be `spec/` (empty
until #1 closes), the graded state is
[`signoff/block-manifest.json`](signoff/block-manifest.json), and the stage of
record is the status fence in [`README.md`](README.md).
[`WORK_PLAN.md`](WORK_PLAN.md) is a generated snapshot of the tracker, not
direction.

## Where it stands

`Design stage: spec`; `Area (measured, post-layout): not yet measured`
([`README.md`](README.md)). Nothing is designed, laid out, simulated on a
device under test, or measured.

On `main` and evidenced:

- **T1 item 10 (repo hygiene) grades `met`**; items 1-9 and 11 are `unmet` /
  `no_evidence`, `tier: null` ([`signoff/README.md`](signoff/README.md)). CI
  runs the hygiene gate and the `klt signoff` drift and manifest gates
  ([`.github/workflows/ci.yml`](.github/workflows/ci.yml); #2).
- **Simulation harness scaffold**: the sky130 corner registry, the `tt_mm`
  mismatch Monte Carlo deck generator, and PVT defaults in
  [`sim/pdk.json`](sim/pdk.json) ([`sim/README.md`](sim/README.md); #3, #5,
  #14).
- **Pure-Python waveform graders** for static noise margin, write margin,
  sense-amplifier offset and clock-to-Q, with hermetic tests
  ([`sim/harness/sram_graders.py`](sim/harness/sram_graders.py); #6).
- **Behavioural Verilog model template, its self-checking bench, and the
  pin-list validator** ([`views/README.md`](views/README.md); #7). The model
  carries no timing and is not evidence for any spec row.

Not on `main`:

- **No ratified spec.** The README table is `DRAFT`;
  [`spec/`](spec/README.md) is empty until #1 closes.
- **No schematics, no layout, no testbench results, no `.lef` or `.lib`**
  ([`design/`](design/README.md), [`layout/`](layout/README.md),
  [`views/`](views/README.md)).

The checklist table in #4 predates the closing of #2 and #3: it still shows
item 10 "in intake" and items 5-7 and 9 waiting on #3. The manifest, not that
table, is the graded state.

## Now

- **Ratify the target spec (#1, PR #11).** PR #11 adds `spec/target-spec.md`
  and `spec/decision-records/DR-0001-target-spec.md` and makes the README table
  a row-for-row copy. On its current head the Judge has approved and the market
  review reads `adequate-for-catalog`; no EE review is recorded against that
  head, so the ratification hold stands (#18). The operator's 2026-12-19
  comment on PR #11 scoped #1 to the `spec`-stage target bounds and assigned
  full-macro timing, noise-margin, power, layout and integration-view evidence
  to the post-design gates of #4. Every other row of work waits on this.

Nothing else is ready to build: the tracker has no open implementation issue
besides #1.

## Next

Once #1 closes, the README stage ladder gives the order:
`spec` → `schematic-sim` → `layout-DRC-LVS-clean` → `extracted-verified`. No
issue is filed yet for any of the following; each is a row of #4.

- **Design sources (T1 item 1)**: the transistor-level schematics in
  [`design/`](design/README.md).
- **Schematic-level verification against the ratified spec (T1 items 5, 6,
  9)**: bitcell SNM and write-margin sweeps, sense-amplifier offset Monte
  Carlo, full PVT corners, and reproducible testbenches, following the harness
  bootstrap named in [`CLAUDE.md`](CLAUDE.md) and using the graders already on
  `main`.

## Later

- **Layout, DRC and LVS (T1 items 2-4)** through klayout-tools
  ([`layout/README.md`](layout/README.md)).
- **Post-layout RC-extracted verification (T1 item 7)**, honouring the
  full-array versus reduced-critical-path rule in [`CLAUDE.md`](CLAUDE.md).
- **Structural power delivery (T1 item 11)** and the `klt erc` supply spec.
- **Generated `.lef` and `.lib` views**, held to one pin list by
  `views/check_pinlist.py` ([`views/README.md`](views/README.md)).
- **Characterization report (T1 item 8)** and the measured area in the README
  status fence.

## Blocked and waiting

- **PR #11** waits on the ratification route in [`CLAUDE.md`](CLAUDE.md): an
  EE review recorded against its current head, or the operator releasing the
  hold. Automated rework on it is capped; a further pass needs an operator
  grant (see the PR's comments).
- **#4 (T1 tracker)** rests on `loom:blocked` until all 11 items pass; items
  1-9 and 11 wait on #1.
- **#18** is an auto-maintained digest of held pull requests, not a work item.

## Not planned

- **A parameterized multi-configuration compiler.** This repository builds one
  fixed macro geometry; the multi-size generator belongs to
  `2AMLogic/sky130-sram-compiler` ([`README.md`](README.md)).
- **A dual-port 8T array, or a built-in ECC/BIST wrapper**
  ([`README.md`](README.md)).
- **Relaxing the ratified spec to make a result pass.** Spec changes go
  through `spec/` with a decision record ([`CLAUDE.md`](CLAUDE.md)).
- **Cell-scoped Liberty `type()` groups in the pin-list validator** (#12,
  closed as not planned; revisit if this project's Liberty writer emits them).

## Open direction questions

1. PR #11's current head has a Judge approval and a market
   `adequate-for-catalog`, but no EE review recorded against it. Does the
   operator release the ratification hold on that head, or should it wait for
   an EE review of the head as scoped on 2026-12-19?
2. Once #1 closes, what is the first design issue? PR #11 leaves the bitcell
   widths to a later decision record; is that record the first step, ahead of
   the schematics for the rest of the macro, or do both proceed together?
3. Is T1 (sim-validated) the end goal for this repository, or is a tape-out
   planned? The README ladder ends at `silicon` and `measurements/` is "empty
   until tape-out", but nothing in the repository says whether one is
   intended.
4. PR #11 notes that a dynamic-SNM grader was planned while the proposed spec
   has no dynamic-SNM row. Should a dynamic-SNM row be added by a later
   decision record, or is dynamic stability out of scope?
5. `layout/toolchain.json` pins klayout-tools by commit and
   `signoff/klt-version` pins it by release. Should the layout flow move to
   the release pin before the first DRC runner is written, so the block has
   one pin?
