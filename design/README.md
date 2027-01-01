# Design

## 256 × 32 macro

[`macro/sram_256x32.spice`](macro/sram_256x32.spice) is the transistor-level
netlist of the whole macro. [`macro/generate.py`](macro/generate.py) derives it
from the block exports described below, so it is never edited by hand. The file
is self-contained: the top, one 128-cell column, and a verbatim copy of each
block export with its SHA-256 in the header.

| Subcircuit | Instances | Connections |
|---|---|---|
| `sram_256x32` | 1 `clock_buffer` | `CLK` to the internal clock `clki` |
| | 46 `input_register` | `CSB`, `WEB`, `ADDR[7:0]`, `WMASK[3:0]` and `DIN[31:0]`, each to a registered net on `clki` |
| | 1 `control` | `clki` and the registered `CSB`, `WEB` and `ADDR[7]` to `en`, `pre_b`, `sae`, `wr` and `sel` |
| | 1 `row_decoder` | the registered `ADDR[6:0]` and `en` to word lines `wl_0` to `wl_127` |
| | 64 `precharge`, 64 `bitcell_column` | one bitline pair `bl_c`, `blb_c` per column, all on `pre_b` and the 128 word lines |
| | 32 `column_mux` | data bit `b` selects column `2b` when `ADDR[7] = 0` and column `2b + 1` when it is 1, onto `io_b`, `iob_b` |
| | 32 `write_driver` | `io_b`, `iob_b` from the registered `DIN[b]`, gated by `wr` and the registered `WMASK[b / 8]` |
| | 32 `sense_amp` | `io_b`, `iob_b` to `DOUT[b]` on `sae` |
| `bitcell_column` | 128 `bitcell` | one bitline pair and one word line each, with storage nodes `q_r`, `qb_r` private to the cell |

The top has 81 scalar ports: `CLK`, `CSB`, `WEB`, `WMASK[3:0]`, `ADDR[7:0]`,
`DIN[31:0]`, `DOUT[31:0]`, `VDD` and `VSS`. The netlist holds 53,536
transistors, 49,152 of them in the 8,192 cells. It is schematic level: it
has no wire resistance or capacitance, and no sizing in it is ratified.

Run these from the repository root. The first three need only Python. The
hygiene job of [CI](../.github/workflows/ci.yml) runs the same three checks on
every pull request, through the unit tests in
[`tests/test_macro_netlist.py`](../tests/test_macro_netlist.py) and
[`views/test_check_pinlist.py`](../views/test_check_pinlist.py).

```sh
python3 design/macro/generate.py --check   # the committed export matches its block exports
python3 views/check_pinlist.py             # its 81 ports match the spec and the Verilog model
python3 design/macro/trace.py              # every address and bit reaches its own cell
python3 design/macro/generate.py           # rewrite the export after a block export changes
```

[`macro/trace.py`](macro/trace.py) flattens the export to transistors and
evaluates it at switch level. It requires one word line per `ADDR[6:0]` code,
one isolated bitline pair per data bit for each value of `ADDR[7]` with BL and
BLB on their own sides, every bitline driven high under precharge, and a
different six-transistor cell with private storage nodes behind each of the
8,192 positions.
[Planted wiring defects](../tests/test_macro_netlist.py) ·
[Pin-list validator](../views/README.md#the-pin-list-validator)

The [full-macro smoke](../sim/macro/README.md) writes and reads the netlist
through its pins in ngspice at nominal TT.

## Candidate 6T bitcell

The candidate uses standard 1.8 V sky130 devices with pull-down, access and
pull-up widths of 0.84, 0.42 and 0.42 µm at L = 0.15 µm. Q and QB are exposed
for storage-node measurements. The hold bench regenerates the SPICE export
and checks it before simulation. [Schematic](bitcell/bitcell.sch) ·
[SPICE export](bitcell/bitcell.spice) · [Nominal hold SNM](../sim/hold_snm/README.md)

## Row decoder

The [row decoder](row_decoder/row_decoder.sch) drives 128 active-high word
lines. It predecodes A[2:0] into eight terms, A[4:3] into four, and A[6:5]
with EN into four gated bank selects. Each row combines one term from each
group in a three-input NAND followed by a word-line inverter. The bank
select connects to the bottom NMOS of every final NAND stack.

The schematic hierarchy uses the sky130 1.8 V NFET and PFET with L = 0.15 µm.
The address inverter widths (N/P) are 0.42/0.84 µm. The two- and three-input
NANDs use 0.84 and 1.26 µm series NMOS respectively, with 0.84 µm parallel
PMOS. The predecode and word-line inverters use 3.36/6.72 µm to drive their
fanout. The input protocol holds the address stable while EN is high and
changes it in the disabled phase.

The [hierarchical SPICE export](row_decoder/row_decoder.spice) exposes
A[6:0], EN, WL[127:0], VDD and VSS in that order. The
[row-path experiment](../sim/row-decoder/README.md) regenerates the export
and checks it byte-for-byte before simulation.

To update the export after a schematic edit, set `PDK_ROOT` to the directory
containing the pinned sky130A variant and run the following command from the repository root.

```sh
klt netlist design/row_decoder/row_decoder.sch --block --relative-paths \
    --pdk sky130A --rcfile "$PDK_ROOT/sky130A/libs.tech/xschem/xschemrc" \
    --symbol-path design -o design/row_decoder/row_decoder.spice
```

## Input register and clock buffer

Schematics (xschem). Set `PDK_ROOT` to the pinned PDK store (default `~/.ciel`);
`xschemrc` here adds the symbol paths.

| File | Contents |
|---|---|
| `input_register.sch` / `.sym` | rising-edge input register (`sky130_fd_pr__nfet_01v8` / `pfet_01v8` only) |
| `clock_buffer.sch` / `.sym` | internal clock buffer for the 46 register clock inputs |
| `input_path.sch` | netlisting top: the buffer and one register |
| `netlist/input_path.spice` | derived netlist; do not edit |

Regenerate the netlist from the repository root, after any schematic change:

```
klt netlist design/input_path.sch -o design/netlist/input_path.spice \
  --rcfile design/xschemrc --block --canonical-wrap --relative-paths
```

Add `--check` to verify the committed file. Characterization:
[`../sim/input-register`](../sim/input-register/README.md).

## Bitline periphery

[Bitline periphery](bitline/) contains the xschem schematics and derived SPICE
subcircuits for one bit's precharge, differential column mux and masked write
driver. The [component bench](../sim/bitline/) describes their ports, sizing,
regeneration check and loaded transient measurements.

## Sense amplifier

Schematics (xschem) and the netlists derived from them.

| Schematic | Netlist | What it is |
|---|---|---|
| `sense_amp.sch` | `netlist/sense_amp.spice` | read sense amplifier, one per data bit: StrongARM latch with an NMOS input pair on `BL`/`BLB`, output inverters, NOR SR latch and `DOUT` buffer. `DOUT = 1` when `V(BL) > V(BLB)` at enable. |

Regenerate and check (the netlist is never edited by hand):

```sh
PDK=sky130A klt netlist design/sense_amp.sch -o design/netlist/sense_amp.spice --block \
    --rcfile design/xschemrc --relative-paths          # add --check to verify
```

## Access control

[Self-timed control](control/README.md) sequences word-line enable, precharge,
sense enable, column select and write enable from the clock and the registered
inputs.
