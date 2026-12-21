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

Status as of 2026-12-21, `main` @ `eb59c88`, with issues and pull requests as
read at 16:50 UTC that day. Their labels move faster than this file, so the
tracker is the live state for them. This file orders the work. It is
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
  a row-for-row copy. Its current head, `21fc0a2`, drew a Judge approval and
  a market `adequate-for-catalog` on 2026-12-19. On 2026-12-21 the EE key
  recorded `request-changes` against that head: `loom:changes-requested` has
  replaced `loom:pr`, `loom:blocked` is still on the PR, and the rework cap
  has stopped further Doctor passes. It waits on the operator (question 1);
  the detail is under "Blocked and waiting". The operator's
  2026-12-19 comment on PR #11 scoped #1 to the `spec`-stage target bounds and
  assigned full-macro timing, noise-margin, power, layout and
  integration-view evidence to the post-design gates of #4. T1 items 1-9 and
  11 wait on this.

Four proposals were filed on 2026-12-21, #24, #25 and #26 under
`loom:architect` and #27 under `loom:hermit`, and Champion evaluated all four
the same day. #1 itself is claimed (`loom:building`) and its work is PR #11.

**Approved for work: #25 and #26.** Champion promoted both to `loom:issue`
([`.github/labels.yml`](.github/labels.yml)), so they are a builder's to
claim. Neither names a dependency on #1.

- **#25** makes the Monte Carlo planner refuse a corner selection that does
  not enable local mismatch, so that distinct seeds cannot stand in for
  mismatch. It is harness-only, tested with the existing PDK-free fixture,
  and protects the statistical evidence of T1 item 6.
- **#26** adds one command that replays a retained ngspice deck from a moved
  or fresh checkout and leaves the retained deck, log and record
  byte-identical. It serves the cold-start reproducibility of T1 item 9.

PR #11 edits a file each of them cites (`sim/harness/corners.py` for #25,
`sim/harness/README.md` for #26), so a change there can conflict with the
ratification PR. Champion's
[approval of #25](https://github.com/2AMLogic/sky130-sram/issues/25#issuecomment-7919539389)
asks the builder to keep clear of the lines PR #11 moves.

**Proposed and parked on #1: #24 and #27.** Each keeps its proposal label and
Champion added `loom:blocked` with the record "Blocked by: #1". Neither is
approved for work. They are under "Next".

## Next

Once #1 closes, the README stage ladder gives the order:
`spec` → `schematic-sim` → `layout-DRC-LVS-clean` → `extracted-verified`. Each
of the following is a row of #4. One proposal, #24, is filed against them; no
issue is filed for the rest.

- **Design sources (T1 item 1)**: the transistor-level schematics in
  [`design/`](design/README.md). #24 proposes the first of them: the xschem
  source of one candidate 6T bitcell, with its device widths and lengths.
- **Schematic-level verification against the ratified spec (T1 items 5, 6,
  9)**: bitcell SNM and write-margin sweeps, sense-amplifier offset Monte
  Carlo, full PVT corners, and reproducible testbenches, following the harness
  bootstrap named in [`CLAUDE.md`](CLAUDE.md) and using the graders already on
  `main`. #24 proposes the first measurement: the hold SNM of that candidate
  cell at the nominal PVT point, through the butterfly grader on `main`,
  reproducible from a fresh checkout. It labels the result candidate-cell
  characterization, not sizing or yield evidence. Read SNM, write margin, the
  corner and mismatch runs, and the sense amplifier have no issue yet.

#24 says it is blocked by #1 and is to use the device choices and operating
conditions that merge through PR #11; Champion parked it on #1.

Also waiting on PR #11, though not a T1 row: #27 would remove the generic
`DEFAULT_*` PVT literals from `sim/harness`, leaving
[`sim/pdk.json`](sim/pdk.json) as the one copy of the supply and temperature
bounds. It names PR #11's merge as its dependency, because that pull request
edits the same lines, and Champion parked it on #1 too.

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
  said on 2026-12-19 what releases the hold:
  - **The automated route** needs an approving EE key on the same head as an
    approving market key. A recorded EE review is not enough by itself: an EE
    `request-changes` sends the PR back to Doctor instead. That is where
    `21fc0a2` stands since 2026-12-21, with the market key at
    `adequate-for-catalog` and the EE key at
    [`request-changes`](https://github.com/2AMLogic/sky130-sram/pull/11#issuecomment-7918340150),
    so this route now needs a reworked head and both keys approving it.
  - **The operator override** in that hold comment, not in `CLAUDE.md`, was a
    comment that opens `clear the hold — <why>`, then
    `./.loom/scripts/merge-pr.sh 11`. This is history, not a current route
    for `21fc0a2`. It was offered while that head carried `loom:pr` and the
    EE key had not posted. The EE `request-changes` has since replaced
    `loom:pr` with `loom:changes-requested`, `merge-pr.sh` merges only a
    `loom:pr` pull request ([`CLAUDE.md`](CLAUDE.md)), and clearing the hold
    does not restore that approval.

  Ratifying PR #11 now takes a head that answers the EE findings, and
  automated rework is stopped: the
  [rework cap](https://github.com/2AMLogic/sky130-sram/pull/11#issuecomment-7918351341)
  parked the PR after each of its last five reviewed heads drew a blocking
  verdict, and a person decides what happens next. The documented way to
  resume rework is the operator's one-cycle Doctor grant, a PR comment that
  names the head and the scope
  ([`.loom/docs/label-state-machine.md`](.loom/docs/label-state-machine.md)).
  The operator
  [granted one](https://github.com/2AMLogic/sky130-sram/pull/11#issuecomment-7869752080)
  on this PR on 2026-12-19. A grant lifts no hold, review requirement or
  merge gate, and a blocking verdict on the head it produces parks the PR
  again.
- **#24 and #27** are proposals Champion parked on #1 with `loom:blocked` on
  2026-12-21 (see "Next").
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

1. How are the EE findings on PR #11 to be answered? Its current head,
   `21fc0a2`, drew an EE `request-changes` on 2026-12-21 with six findings
   (F1 to F6), and that review marks six of the 18 rows
   `insufficient-evidence`. The PR is parked at the rework cap with
   `loom:changes-requested` and `loom:blocked`, so no Doctor pass runs on it
   without the operator. Does the operator grant another one-cycle Doctor
   pass, and with what scope: all six findings, or a named subset? F6 leaves a
   choice open in its own text: itemize the rest of the read and write energy
   budgets, or gate those two rows as recorded-only. The head that results
   needs the Judge, EE and market reviews again before it can be ratified.
2. Once #1 closes, what is the first design step? The spec proposed in PR #11
   leaves the bitcell widths to a later decision record, ratified once this
   repository has its own characterization, and names candidate widths to
   start from. #24 already proposes the first piece of that characterization:
   one candidate 6T cell in xschem and its nominal hold SNM, blocked by #1. Is
   #24 the first step? Does the rest of what the width record needs (read
   SNM, write margin, and the corner and mismatch conditions of the stability
   rows) extend #24's experiment or get its own issues? Do the schematics for
   the rest of the macro wait for the width record, or proceed alongside it?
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
