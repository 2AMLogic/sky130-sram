# views

The integration views of the 256 x 32 SRAM macro: the behavioural Verilog model,
and -- once the macro exists -- its generated `.lef` abstract and `.lib` timing
views. `check_pinlist.py` holds every one of them to the same pin list.

| | |
|---|---|
| `sram_256x32.v` | behavioural (functional-only) Verilog model. A **template**: its port names follow issue #1's draft and stay provisional until `spec/target-spec.md` is ratified |
| `tb_sram_256x32.v` | self-checking bench for the model (16 checks, `TB-RESULT: PASS` / `FAIL`) |
| `check_pinlist.py` | the pin-list validator and the `iverilog` smoke: `python3 views/check_pinlist.py` |
| `test_check_pinlist.py` | its unit tests over synthetic fixtures: `python3 views/test_check_pinlist.py` |
| `*.lef`, `*.lib` | none yet: empty until the macro exists |

## Interface (the template's -- not a ratified spec)

| Pin | Direction | Width | Role in the model |
|---|---|---|---|
| `CLK` | input | 1 | Clock: every rising edge samples `CEB` and `WEB` |
| `CEB` | input | 1 | Chip enable, active low; high is an idle cycle |
| `WEB` | input | 1 | Write enable, active low |
| `WMASK[3:0]` | input | 4 | Per-byte write mask, active high; ignored on a read |
| `ADDR[7:0]` | input | 8 | Word address |
| `DIN[31:0]` | input | 32 | Write data |
| `DOUT[31:0]` | output | 32 | Registered read data; X before the first read |
| `VDD` | inout | 1 | 1.8 V supply |
| `VSS` | inout | 1 | Ground |

Nothing here ratifies anything: issue #1 settles the names (`CEB` is its
`CEB`/`CSB` either/or), the polarity of `WMASK`, and the supply set. When it
does, the model header and this table change together in one PR, and the
validator shows whatever else still disagrees. The model carries **no timing**
(no `specify` block, no delays, no setup/hold checks) and is not evidence for
any spec row; `VDD` and `VSS` are ports only so that every view names the same
pins.

## The pin-list validator

```
python3 views/check_pinlist.py                  # from the repository root
python3 views/check_pinlist.py --spec spec/target-spec.md --spec spec/other.md
```

It reads the spec and README pin tables, the Verilog header, the LEF and the
Liberty view, each into one pin list (a name, an `input` / `output` / `inout`
direction and, for a bus, its `[hi:lo]` range), and every source that is
present must agree with the first of them:

| Source | Read as | Default under the repository root |
|---|---|---|
| spec | a Markdown pin table | `spec/target-spec.md` (`--spec` adds or replaces) |
| README | a Markdown pin table | this file's table above |
| Verilog | the ANSI header of `module sram_256x32 (...)` | `views/sram_256x32.v` |
| LEF | the `PIN` blocks of the `MACRO`; `A[0]`, `A[1]` ... group into the bus `A` through `BUSBITCHARS` | every `views/*.lef` |
| Liberty | the `pin ()`, `bus ()` (through its `type`) and `pg_pin ()` groups of the one `cell ()` | every `views/**/*.lib` |

A pin one source does not name is reported as missing, a pin only it names as
extra (both together, as a possible rename), and a pin whose direction or bus
range differs is reported on its own. Exit 0 when everything present agrees and
the smoke did not fail; exit 1 otherwise.

**Skips are explicit, never silent.** A source that is missing prints a
`SKIP <source>: <reason>` line and takes no part in the comparison; a source
that is present but does not read as the shape its row above describes is a
`FAIL`, never a skip. Fewer than two sources present and readable prints a
`NOTE` that nothing was cross-checked. Today the tree carries the README table
and the model, so the run reads:

```
SKIP spec:spec/target-spec.md: spec/target-spec.md not found -- no ratified pin table yet
SKIP lef:views: no *.lef under views/ -- no abstract view generated yet
SKIP liberty:views: no *.lib under views/ -- no Liberty view generated yet
PASS readme:views/README.md <-> verilog:views/sram_256x32.v: pins agree
PASS iverilog: TB-RESULT: PASS (all sram_256x32 model checks)
```

**The Markdown pin-table contract.** The first GFM table whose header row
carries a `Pin` (or `Name` / `Port`) column and a `Direction` column is the pin
table; every other table is left alone. Each row names a pin as `NAME` or
`` `NAME[hi:lo]` `` with a direction of `input`, `output` or `inout`; a `Width`
(or `Bits`) column may carry the width instead of a range, and must agree with
one when both are present. A spec that carries its pin list in any other shape
fails the validator rather than being skipped, so the shape and the parser get
fixed together.

**The `iverilog` smoke.** With `iverilog` on `PATH` the model is compiled
(`-g2012 -Wall`; a warning is reported in the `PASS` line, an error fails the
run), and with `vvp` too the bench beside it is run and must print `TB-RESULT:
PASS`. A tool missing from `PATH` prints `SKIP iverilog: ...` naming it, so a
unit-test CI without the simulator has nothing to fail on.

## Tests

`test_check_pinlist.py` needs no simulator and no PDK: each view is rendered
from one synthetic pin list, so a consistent set passes and a planted defect
(a dropped pin, a renamed pin, a bus-width or direction change) fails naming
the view and the pin. The skip, fail and pass paths of the smoke are driven
through an injected tool lookup and process runner; the committed model and
bench are compiled for real only when `iverilog` is on `PATH`.
