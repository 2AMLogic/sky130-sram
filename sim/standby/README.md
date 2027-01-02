# standby: array and periphery standby leakage

Early, schematic-level evidence on the "Standby leakage current" row of the
[target specification](../../spec/target-spec.md#power-rows): at most 5 uA
(stretch 2 uA) at tt / 25 C / 1.80 V, measured into `VDD`. The row is graded
**post-layout**, so nothing here closes it.

## Method

Each circuit is solved alone, at DC, in each idle state, with an ideal source
on every port. Its current is the sum of the current delivered by all its
sources held at VDD: its own supply plus the bitlines, buses and logic inputs
held high. By Kirchhoff's law that is what the unit returns to ground, so each
leakage path is counted in exactly one unit. For example, the current a bit
cell draws from a bitline is counted in the cell, not again in the precharge.
The array total is the unit current times the instance count. **This is not a
full-array simulation.**

Storage nodes and the unit outputs (cell `Q`/`QB`, latch nodes, gate, register
and clock-buffer outputs) are also
held at their rail by sources, which picks the stored state without relying on
the solver. A held node differs from the real one only by the on-transistor's
drop at leakage current. A source that carries more than its unit's whole
current means the held level is wrong, and voids the point. That check cannot
see a clamp that fights an output driver, because the fight is part of the
unit's total. So `DOUT` is left open and its solved level checked, and the
whole-decoder cross-check clamps no gate output.

| Block | Instances | Units measured |
|---|---:|---|
| [bit cell](../../layout/bitcell/upstream/bitcell_6t.spice) | 8,192 | stored 0 and stored 1 |
| precharge | 64 | on |
| column mux | 32 | `SEL` 0 and 1 |
| write driver | 32 | `DIN` × `MASK`, `WR` low |
| sense amplifier (with output latch and `DOUT` buffer) | 32 | `DOUT` latched 0 and 1 |
| input register | 46 | `D` × held `Q` |
| clock buffer | 1 | `CLK` low |
| row decoder (with 128 word-line drivers) | 1 | every gate type and input vector |

The row decoder is static CMOS with unloaded outputs, and the models pass no
gate current. Its current is therefore the sum over its 295 gates, weighted by
the netlist for any of the 128 addresses. Solving the whole decoder at once
does not converge at the low `gmin` used here. At ngspice's default `gmin` it
does, and each record compares the two at the recorded address.

## Idle levels assumed

`CSB` high and `CLK` low, per the spec. The internal levels below are set by
the [control block](../../design/control/README.md) (#45). This bench does not
simulate it, so they are assumptions here.

| Signal | Level |
|---|---|
| word-line enable `EN`, all `WL` | low |
| `PRE_B` | low (precharge on) |
| all array `BL`/`BLB` | VDD |
| `IO`/`IOB` | VDD (connected to the selected pair, which is always one of two) |
| `SAE` | low (amplifier precharged) |
| `WR` | low |
| `SEL` = registered `ADDR[7]` | low |
| `CLKI` | low |

**Recorded pattern** (graded): checkerboard array (4,096 cells of each state),
`ADDR` = 0, `DIN` = 0, `WMASK` = 0, `CSB` = 1, `WEB` = 1, every register
output equal to its pin, sense-amplifier latches holding 0. `DOUT` is
unloaded. The records also give each block in its highest measured state at
once, which bounds the choice of pattern, address and held data.

## Grading

The total leaves out the [self-timed control block](../../design/control/README.md)
and its delay line (#45), which this bench does not measure yet, so it is
**partial**. A partial total above 5 uA fails. A
partial total below it is recorded as not established, never as met. The other
44 PVT points are reported without a verdict.

## Solver settings

- `gmin` = 1e-15 on the grid, repeated at 1e-16 at the typical point. The
  total must change by less than 1 %. ngspice's default 1e-12 is comparable to
  a cell's leakage and inflates the total; each record shows by how much.
- `abstol` = 1e-14, `reltol` = 1e-3. With `abstol` = 1e-16 and `reltol` =
  1e-6, floating stack nodes stop the DC solve from converging. ngspice then
  falls back to a source ramp ("Transient op") whose result showed up to
  microamps that are not there. A log containing that fallback is rejected.
- Some cold and typical-temperature points away from the graded one do not
  converge at those tolerances. Each point but the graded one is also solved at
  `abstol` = 1e-12, `reltol` = 2e-2, `vntol` = 1e-3, used only where the first
  solve fails. The record names those points and states how far the two solves
  differ where both succeed.
- Every unit's sources must sum to zero within 0.1 % + 1 pA.

## Planted faults

At the typical point two faults are substituted into the total, and the run
fails unless each takes it over 5 uA:

- **word line high**: the 64 cells of one row with `WL` at VDD;
- **leaky device**: an off PMOS (W = 1 um, m = 100) from `BL` to ground in
  every cell that stores 0.

## Limits

Gate tunnelling is not modelled (`igcmod` = `igbmod` = 0). There are no wiring
parasitics, well or substrate leakage beyond the device junctions, tie cells
or mismatch. Sub-picoamp unit currents are at the solver's noise level and do
not matter to the total. The cell widths (0.84 / 0.42 / 0.42 um, L = 0.15 um)
are DR-0001's unratified candidates, on standard 1.8 V devices.

## Reproduce

Needs klt, xschem, ngspice 47, the PDK revision pinned in
[`../toolchain.json`](../toolchain.json) and, for the grid, batch-fleet submit
access. The submit host needs the AWS CLI, its configured `batch-runner-submit`
profile and the fleet provisioner (`KLT_BATCH_PROVISION_SCRIPT`). The runner
checks each deck's reported ngspice version against the committed minimum
before grading either a new batch run or a collected one.

From the repository root:

```sh
python3 sim/standby/testbench/run.py --record                                   # 45 points on the fleet
python3 sim/standby/testbench/run.py --backend local --points tt_25c_1.80v      # one point here
python3 -m unittest discover -s sim/standby -t sim/standby                      # no PDK needed
```

The row-decoder netlist is checked against its schematic before anything runs.
The preflight gives xschem a temporary writable profile. The local run was
verified with klt `0.9.2.dev111+g978f7464fae1` and uses the PDK discovered by
the harness when `PDK_ROOT` is unset.
The bit cell is the netlist the [layout](../../layout/README.md) is verified
against; its schematic is in the compiler repository.
Records and their decks and logs are append-only.

## Records

| Record | Status |
|---|---|
| [`20261229-211837-163c14e`](records/20261229-211837-163c14e.md) | made before the corrections below, not yet replaced; typical point and checks complete, 20 of the other 44 points solved, 24 void |

The void points (all of -40 C, and `ss`, `fs`, `sf` at 25 C) did not converge at
the tight tolerances. That run predates the relaxed fallback solve, which has
not yet run on the fleet: later submissions were refused for capacity or did
not launch in time. The record was taken from the finished job with
`run.py --collect`. Among the solved points, 13 are above 5 uA (hot and
fast-NMOS corners; no bound applies there).

That record was made with `DOUT` and the whole-decoder outputs held by ideal
sources, so it did not check those levels, and its decoder cross-check was not
independent of the logic table. It also names the worker's klt 0.10.9 as the
client; its retained report gives the client as `0.10.16.dev370+gf51f301c52d7`.
The bench now leaves those nodes open, but no record has been made with it:
four fleet submissions over two passes did not get capacity in time. Its decks differ from
the recorded ones, so the old job cannot be collected again.
