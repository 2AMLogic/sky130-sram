# Self-timed access control

[`control.sch`](control.sch) turns the buffered clock and the registered
inputs into the enables of one access. [`control.spice`](control.spice) is
its derived netlist. Characterization:
[`../../sim/control`](../../sim/control/README.md).

| Port | Direction | Meaning |
|---|---|---|
| `CLKI` | in | output of the [clock buffer](../clock_buffer.sch) |
| `CSB_Q` | in | registered chip select, active low |
| `WEB_Q` | in | registered write enable, active low |
| `ADDR7_Q` | in | registered column address bit |
| `EN` | out | word-line enable, to the [row decoder](../row_decoder/row_decoder.sch) |
| `PRE_B` | out | precharge, active low, to the [prechargers](../bitline/precharge.sch) |
| `SAE` | out | sense enable, reads only, to the [sense amplifiers](../sense_amp.sch) |
| `WR` | out | write enable, writes only, to the [write drivers](../bitline/write_driver.sch) |
| `SEL` | out | column select, to the [column muxes](../bitline/column_mux.sch) |

## Operation

1. A delayed copy of `CLKI` makes a short pulse, after the registers and the
   address predecode have had time to settle and the prechargers have
   absorbed the column-select transition. If `CSB_Q` is low the pulse sets
   an access latch. A deselected cycle produces no enable.
2. The latch drives `EN` and releases `PRE_B`.
3. A delay line of 8 stages is gated by the latch. Its second stage enables the
   sense amplifiers on a read. Its end resets the latch, which fixes the
   word-line pulse width. Each stage is gated, so the line empties as soon as
   the latch falls.
4. Trailing inverter copies of the latch hold precharge off until the word
   line has fallen, and time `WR`.

The pulse does not depend on the clock's duty cycle or period. The access must
still finish inside one cycle; the bench grades that at 10 ns.

`SEL` is a buffer of `ADDR7_Q`. It changes while the bitlines are precharged.

## Sizing

Logic and buffers use L = 0.15 µm. The launch delay, delay line and trailing
copies use L = 0.5 µm with widths of 0.42 µm for NMOS and 0.84 µm for PMOS.
The delay-line NAND uses 0.42 µm for both. Launch stages LD2 and LD3 use
L = 0.15 µm except for the LD3 pull-up (`MPLD3`, L = 0.30 µm).
Its slower rising edge lets the bitlines settle after `SEL` switches and
before the latch releases precharge. Final
buffers are 40 times a 0.65/1.0 µm inverter for `PRE_B` and `SAE`, 20 times
for `WR` and 64 times for `SEL`, for the 64 bitline pairs or 32 data bits
they drive.

## Replica column or delay line

DR-0001 leaves this choice to the periphery work. **This block uses a delay
line.**

- The spec's binding timing number here is a floor, a word-line pulse of at
  least 2.0 ns. A replica column ends the pulse when a dummy bitline has
  swung. In the bench the real bitline reaches the required 100 mV within a few
  tenths of a nanosecond of the word line, so a replica would still need a
  separate delay to meet the floor.
- Sense timing is dominated by the control and decoder logic, not by bitline
  development. A delay line built from the same transistors follows that logic
  across process, voltage and temperature.
- A replica's value is that it copies the bitcell and bitline load. The
  bitcell widths are not ratified and there is no layout, so that match cannot
  be assessed. A replica also costs a column and its own word-line model.

The costs of the choice:

- The delay line does not track bitline capacitance, cell current or cell
  mismatch. The margin between the differential and `SAE` has to cover them.
- Delay varies with corner. At a 10 ns clock the far-end pulse ranges from
  2.16 ns (`ff_-40c_1.95v`) to 5.99 ns (`ss_125c_1.62v`). The smallest
  measured slack to the next clock ramp is 0.10 ns. The longest pulse
  alone exceeds the 5.56 ns stretch period.
  [45-point pre-layout characterization](../../sim/control/records/20261230-085957-7f4bde0.md)

Revisit it if extracted bitlines, or mismatch analysis of the cell, show that
the sense margin at the delay-line tap is not enough.

## Open concern: read energy

A word line held for 2.0 ns or more lets every cell on the row discharge its
bitline nearly to ground, including the 32 half-selected pairs. By the 65 fF
bitline assumption that is 64 × 65 fF × (1.8 V)², about 13.5 pJ per read at
1.8 V, against a 15 pJ target for the whole read. DR-0001's half-selected line
item is far smaller. This is an estimate, not a measurement. It follows from
the minimum pulse width with full-swing bitlines, so choosing a replica column
would not by itself remove it.

## Regenerate the netlist

From the repository root, with `PDK_ROOT` set to the pinned store. Add
`--check` to verify the committed file.

```sh
klt netlist design/control/control.sch -o design/control/control.spice \
  --rcfile design/xschemrc --block --canonical-wrap --relative-paths --pdk sky130A
```

The schematic connects devices by net labels and has no drawn wires.
