# Work Plan

Backlog snapshot from current GitHub label state, maintained by the Guide role.

The body below is a snapshot of GitHub label state as of the last merged docs-maintenance PR — it may lag live labels until the next one merges. The `_Generated:` stamp at the top of the generated region dates the snapshot; `git log -1 -- WORK_PLAN.md` finds the merge that wrote it.

<!-- Maintained automatically by the Guide triage agent. Manual edits are fine but may be overwritten. -->

<!-- guide:plan-body:start -->
_Generated: 2026-12-30T05:56:15Z (snapshot; compare against live labels)_
## Operator Attention: Merge-Risk-Hold Pileup

Judge-approved PRs under a hold (`loom:blocked` or `loom:operator`) — a human merge decision, or the prerequisite shown, is missing.

_None._

## Very Important

`loom:very-important` (one counts per workspace); every stage takes these first.

_None._

## Important

`loom:important`; taken before unlabelled work.

- **#24**: Measure hold noise margin on a netlisted sky130 6T bitcell
- **#45**: Verify the self-timed SRAM control block at all 45 PVT corners
- **#46**: Measure read stability, write margin and read current of the 6T cell at all 45 corners
- **#48**: Finish the sense amplifier offset runs at the remaining 19 of 21 points

## Ready

Human-approved issues (`loom:issue`) ready for implementation — excluding held (`loom:blocked`/`loom:operator`/`loom:frozen`), `loom:building`, and issues with an open linked PR (native admission `OPEN_PR`; listed under Issues with Open PRs).

- **#45**: Verify the self-timed SRAM control block at all 45 PVT corners

## Issues with Open PRs (Not Dispatchable)

`loom:issue` issues an open linked PR already holds — native admission would refuse them (`OPEN_PR`); listed with the PR and its stage, not counted above.

_None._

## In Progress

Issues currently being built (`loom:building`).

- **#49**: Measure standby leakage of the array and its periphery against the 5 uA limit

## PRs Awaiting Review

PRs waiting on Judge (`loom:review-requested`).

- **#53**: sim: standby-leakage bench for the array and periphery (partial: 24 corners void)

## Approved (Awaiting Merge)

PRs that passed review (`loom:pr`); unmarked PRs are queued for Champion auto-merge, PRs marked `*(held …)*` are not (the hold decides), and PRs marked `*(draft: not queued)*` are drafts the Champion queue skips.

_None._

## Proposed

Issues carrying `loom:curated`.

- **#45**: Verify the self-timed SRAM control block at all 45 PVT corners *(curated)*
- **#46**: Measure read stability, write margin and read current of the 6T cell at all 45 corners *(curated)*
- **#48**: Finish the sense amplifier offset runs at the remaining 19 of 21 points *(curated)*
- **#49**: Measure standby leakage of the array and its periphery against the 5 uA limit *(curated)*

## Proposed (Architect / Hermit)

- **#24**: Measure hold noise margin on a netlisted sky130 6T bitcell *(architect)*
- **#27**: Remove the generic DEFAULT_* PVT literals from sim/harness: sim/pdk.json already owns those bounds *(hermit)*
- **#36**: Remove layout/toolchain.json: an unread second klayout-tools pin beside signoff/klt-version *(hermit)*
- **#41**: Remove the identity mapping and second copy in evidence.from_manifest *(hermit)*
- **#42**: Remove unused sets= shortcut from register_corner and keep register_corner_set as the group writer *(hermit)*
- **#44**: Use one field map for PVT sensitivity groups and their diagnostic labels *(hermit)*
- **#54**: Share one ngspice waveform reader across the control and row-decoder benches *(hermit)*
- **#55**: Share the sense-amplifier batch writer across campaign and sizing builds *(hermit)*
- **#57**: Share one configured PVT grid builder across the four block benches *(hermit)*
- **#59**: Use one ngspice batch launcher and log writer for simulation and replay *(hermit)*
- **#60**: Remove the unused allow_unswept_axes grading option *(hermit)*

## Epics

_None._

## Backlog Balance

| Bucket | Count |
|------|-------|
| Operator merge-risk holds | 0 |
| Very important | 0 |
| Important | 4 |
| Ready (`loom:issue`, net of holds/building/open-linked-PRs) | 1 |
| In Progress (`loom:building`) | 1 |
| Held, no other bucket | 2 |
| PRs awaiting review | 1 |
| Approved PRs awaiting merge | 0 |
| Curated | 4 |
| Architect / Hermit proposals | 11 |
| Active epics | 0 |
<!-- guide:plan-body:end -->
