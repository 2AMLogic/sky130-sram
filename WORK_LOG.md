# Work Log

Chronological record of completed work in this repository, maintained by the Guide role.

Entries are grouped by date, newest first. Each entry references the merged PR or closed issue.

<!-- Maintained automatically by the Guide triage agent. Manual edits are fine but may be overwritten. -->

## Archives

## Entries

### 2026-12-31

- **PR #69**: Remove the identity mapping and second copy in evidence.from_manifest
- **PR #70**: Share one configured PVT grid builder across the four block benches
- **PR #64**: Remove duplicate PVT defaults from the simulation harness
- **PR #66**: Measure nominal hold SNM on the candidate sky130 6T bitcell
- **PR #65**: Use one ngspice batch launcher and log writer for simulation and replay
- **PR #68**: Use one field map for PVT sensitivity groups and their diagnostic labels
- **PR #67**: Share the sense-amplifier batch writer
- **PR #63**: refactor: share the ngspice wrdata reader across SRAM benches
- **Issue #41** (closed): Remove the identity mapping and second copy in evidence.from_manifest
- **Issue #57** (closed): Share one configured PVT grid builder across the four block benches
- **Issue #27** (closed): Remove the generic DEFAULT_* PVT literals from sim/harness: sim/pdk.json already owns those bounds
- **Issue #24** (closed): Measure hold noise margin on a netlisted sky130 6T bitcell
- **Issue #59** (closed): Use one ngspice batch launcher and log writer for simulation and replay
- **Issue #44** (closed): Use one field map for PVT sensitivity groups and their diagnostic labels
- **Issue #55** (closed): Share the sense-amplifier batch writer across campaign and sizing builds
- **Issue #54** (closed): Share one ngspice waveform reader across the control and row-decoder benches
- **Issue #36** (closed): Remove layout/toolchain.json: an unread second klayout-tools pin beside signoff/klt-version

### 2026-12-30

- **PR #62**: Fix precharge release and verify all 45 self-timed control corners
- **PR #58**: sim(control): record the 45-corner self-timed control campaign
- **Issue #45** (closed): Verify the self-timed SRAM control block at all 45 PVT corners

### 2026-12-29

- **PR #52**: sim(sense-amp): support all 21 offset points (campaign not yet run)
- **PR #51**: feat(control): self-timed access control block and bench (partial: 45-corner record pending)
- **PR #50**: Verify a tapped 6T bitcell and mirrored 4×4 SRAM array
- **PR #43**: Sense amplifier: decision check with overdrive bounded at BL/BLB (two points)
- **PR #39**: Read sense amplifier: schematic, offset bench and two-point mismatch record
- **PR #37**: Design and characterize the one-bit SRAM bitline periphery
- **PR #40**: Add the input register and clock buffer with 45-corner setup, hold and pulse-width evidence
- **PR #38**: Design and characterize the 128-row decoder and word-line drivers
- **Issue #47** (closed): Decide on a layout for the 6T cell and check a small tiled array with DRC and LVS
- **Issue #31** (closed): Design the read sense amplifier and measure its offset at two corners
- **Issue #32** (closed): Design the precharge, column mux and write driver for one bit
- **Issue #34** (closed): Design the input register and measure setup and hold at all 45 corners
- **Issue #33** (closed): Design the row decoder and word-line driver for 128 rows

### 2026-12-28

- **PR #11**: docs(spec): add target spec and DR-0001 ratification record
- **Issue #1** (closed): Draft and ratify the target spec

### 2026-12-22

- **PR #28**: feat: add harness replay for retained ngspice decks
- **Issue #26** (closed): Replay a retained ngspice deck from a fresh checkout

### 2026-12-21

- **PR #29**: fix: require a mismatch-enabled corner in Monte Carlo plans
- **PR #23**: docs: write the roadmap
- **Issue #25** (closed): Require a mismatch-enabled model section when planning local-mismatch samples

### 2026-12-19

- **PR #9**: feat: add repo hygiene gate, CI workflow and signoff manifest
- **Issue #2** (closed): Bootstrap T1 item 10 signoff manifest and CI workflow

### 2026-12-17

- **PR #19**: Bump Repo Skills 0.29.15 -> 0.29.20

### 2026-12-16

- **PR #16**: feat: add pure-Python SRAM waveform graders with hermetic tests
- **PR #17**: fix: source PVT fallbacks and matrix mandate from sim/pdk.json
- **Issue #3** (closed): Bootstrap block-specific simulation and verification harness extensions
- **Issue #6** (closed): Add pure-Python SRAM waveform graders (SNM, write margin, SA offset, t_clk_to_q)
- **Issue #14** (closed): Wire testbench.load() and report.matrix_conformance() PVT fallbacks to sim/pdk.json

### 2026-12-15

- **PR #13**: feat: wire sky130 corners and tt_mm Monte Carlo deck generation
- **PR #10**: feat: add behavioural Verilog model template and pin-list validator
- **Issue #12** (closed): check_pinlist: resolve Liberty bus_type against cell-scoped type() groups, not only library scope
- **Issue #5** (closed): Wire sky130A 1.8 V PVT corners and tt_mm Monte Carlo deck generation
- **Issue #7** (closed): Add behavioural Verilog model template and views pin-list validator
