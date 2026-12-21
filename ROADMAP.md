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
- **Pure-Python waveform graders** for static and dynamic noise margin, write
  margin, sense-amplifier offset and clock-to-Q, with hermetic tests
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
  a row-for-row copy. Its current head, `21fc0a2`, has a Judge approval
  (2026-12-19) and a market `adequate-for-catalog`; the EE key recorded
  `request-changes` against that head on 2026-12-21, so the ratification hold
  stands (#18). What releases it is under "Blocked and waiting". The
  operator's 2026-12-19 comment on PR #11 scoped #1 to the `spec`-stage target
  bounds and assigned full-macro timing, noise-margin, power, layout and
  integration-view evidence to the post-design gates of #4. Every other row of
  work waits on this.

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

- **PR #11** is held for ratification. The standing rule in
  [`CLAUDE.md`](CLAUDE.md) is independent EE and market reviews recorded
  against the head, then operator ratification; a later push repeats the
  reviews on the new head. Champion's
  [hold comment on `21fc0a2`](https://github.com/2AMLogic/sky130-sram/pull/11#issuecomment-7870001017)
  says what releases the hold:
  - **The automated route** needs an approving EE key on the same head as an
    approving market key. A recorded EE review is not enough by itself: an EE
    `request-changes` sends the PR back to Doctor instead. That is where
    `21fc0a2` stands since 2026-12-21, with the market key at
    `adequate-for-catalog` and the EE key at
    [`request-changes`](https://github.com/2AMLogic/sky130-sram/pull/11#issuecomment-7918340150),
    so this route now needs a reworked head and both keys approving it.
    Automated rework on PR #11 is capped; a further Doctor pass needs an
    operator grant (see the PR's comments).
  - **The operator override** is documented in that hold comment, not in
    `CLAUDE.md`: a comment that opens `clear the hold — <why>`, then
    `./.loom/scripts/merge-pr.sh 11`. The hold comment predates the EE key's
    `request-changes` on that head.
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

1. PR #11's current head, `21fc0a2`, has a Judge approval and a market
   `adequate-for-catalog`, and since 2026-12-21 an EE `request-changes`. The
   automated route needs an approving EE key on the same head as an approving
   market key, so it now needs a reworked head, and automated rework on PR #11
   is capped. Does the operator grant a further Doctor pass to answer the EE
   findings, with the reviews repeated on the new head, or use the override
   documented in Champion's hold comment (`clear the hold — <why>`, then
   `./.loom/scripts/merge-pr.sh 11`) on `21fc0a2`?
2. Once #1 closes, what is the first design issue? PR #11 leaves the bitcell
   widths to a later decision record; is that record the first step, ahead of
   the schematics for the rest of the macro, or do both proceed together?
3. Is T1 (sim-validated) the end goal for this repository, or is a tape-out
   planned? The README ladder ends at `silicon` and `measurements/` is "empty
   until tape-out", but nothing in the repository says whether one is
   intended.
4. A dynamic-SNM grader is already on `main` (`dynamic_snm` in
   [`sim/harness/sram_graders.py`](sim/harness/sram_graders.py); #6), while
   the spec proposed in PR #11 has no dynamic-SNM row. Should a later decision
   record add a dynamic-SNM row, or is dynamic stability out of scope?
5. `signoff/klt-version` pins klayout-tools by release and is named the one
   owner of the pin ([`signoff/README.md`](signoff/README.md)).
   [`layout/toolchain.json`](layout/toolchain.json) has not chosen a pin: it
   calls itself a bootstrap starter and its `klt_install` and
   `klt_last_verified_commit` fields placeholders, to be filled in when the
   layout harness first comes up. When the first layout runner is brought up,
   should it adopt and verify the signoff release, so the block has one
   klayout-tools pin?
