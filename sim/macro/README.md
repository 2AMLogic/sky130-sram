# Full-macro write and read smoke (nominal, schematic level)

This bench simulates every transistor of the
[256 × 32 macro netlist](../../design/README.md#256--32-macro) in one ngspice
transient and drives it only through its 81 pins. It is a nominal
schematic-level functional smoke at `tt`, 25 °C and 1.80 V. The netlist has no
wire resistance or capacitance, so the bitline and word-line loads are device
capacitance only. It closes no spec row. Sizing ratification, layout and
spec-row signoff remain separate.

**Recorded result: PASS.** Both reads returned the expected word on all 32
bits, and the same grader failed the planted fault on exactly the nine bits it
must. [Record](records/20270101-152935-f76469a.md) ·
[All grades](records/20270101-152935-f76469a.json) ·
[Decks, netlists and waveforms](corners/20270101-152935-f76469a/run.tar.xz)

| Run | Read of `A7` | Read of `11` | Result |
|---|---|---|---|
| Smoke | `DEADBEEF` | `CA34BA78` | pass, all 64 bits as expected |
| Planted mask fault | `DEADBEEF` | `CA3456BE` | fault detected, 9 bits wrong |

## Stimulus

`CLK` has a 10 ns period and rises from 1.0 ns in each cycle. Every input is
an ideal source with 0.47 ns rail-to-rail ramps (condition A) that moves 7 ns
into the cycle before the one that samples it. Each `DOUT` pin carries
27.56 fF.

| Cycle | Operation | `ADDR` | `DIN` | `WMASK` | Expected |
|---:|---|---|---|---|---|
| 0 | deselected | `00` | `00000000` | `0000` | |
| 1 | write | `A7` | `DEADBEEF` | `1111` | |
| 2 | write | `11` | `CAFEBABE` | `1111` | |
| 3 | write | `11` | `12345678` | `0101` | bytes 0 and 2 change, bytes 1 and 3 are kept |
| 4 | read | `A7` | `21524110` | `1111` | `DOUT` = `DEADBEEF` |
| 5 | read | `11` | `35CB4587` | `1111` | `DOUT` = `CA34BA78` |

The two addresses differ in `ADDR[7]`, which picks the bitline pair, and in
four row bits. The masked write differs from the stored word in all four
bytes. On a read, `DIN` holds the complement of the expected word with every
mask bit set, so a read that wrote would fail its own check. The expected
words follow the rule of the [Verilog model](../../views/sram_256x32.v).

**Starting contents.** Each bit of the two written words starts as the
complement of its first write, so every full write has to flip all 32 cells.
Every other cell starts in a checkerboard, (row + column) mod 2. The deck sets
this with one ideal switch per storage node: 1 kΩ to its rail during the
operating point, 1 TΩ from 0.5 ns on. These 16,384 switches are the only deck
elements that touch a net inside the macro. ngspice 47 takes time quadratic in
the node count for each operating-point iteration with `.ic` on that many
nodes, and the switches avoid it.

## Checks

| Check | Criterion |
|---|---|
| Starting contents | at 0.9 ns, before the first clock edge, all 64 storage nodes of the two words hold the complement of their first write |
| Read data | all 32 `DOUT` bits equal the expected word, sampled 5.0 ns after the 50 % point of the rising `CLK` edge that samples the read |
| Logic levels | a node is 1 at or above 0.9 VDD (1.62 V) and 0 at or below 0.1 VDD (0.18 V); anything between is invalid and fails |
| Complete traces | the waveform file has exactly the saved columns and ordered, finite samples from 0 to 60 ns; otherwise the run has no result and cannot pass |

The sampling delay is the 5.0 ns `t_AA` bound of the
[target spec](../../spec/target-spec.md#timing-rows). This bench does not
measure `t_AA`.

**Planted fault.** A second deck runs the same stimulus on a copy of the
netlist in which the write drivers of bytes 0 and 1 take each other's
registered mask bit. Full writes are unaffected. The masked write then leaves
byte 0 unchanged, though it should change, and overwrites byte 1, though it
should be kept, so address `11` reads `CA3456BE`. The same grader, with the
same expected words, must fail exactly the nine bits in which that word
differs from `CA34BA78` and no others.

## Reproduce

The recorded run used ngspice 47 and the [pinned sky130A PDK](../toolchain.json)
on a batch worker. klt 0.10.19.dev89 submitted it and klt 0.10.9 ran it. Each
deck took about 16 minutes on one thread. From the repository root, the first
command checks that the committed netlist is current and traces clean, then
submits the smoke and its planted fault as one batch job. The request allows up
to 600 seconds to wait for fleet capacity. The second command grades the
finished run directory again and appends a record: a Markdown table, a JSON of
every grade, and a bundle with both decks, both netlists and both waveform
files. A record is written only for a passing smoke with its detected fault.

```sh
python3 sim/macro/run.py
python3 sim/macro/run.py --regrade sim/macro/_build/run-XXXXXXXX --record
```

To regrade the retained waveforms without simulating, unpack a bundle and
grade it. This reproduces the recorded grades.

```sh
mkdir /tmp/macro-smoke
tar -xJf sim/macro/corners/20270101-152935-f76469a/run.tar.xz -C /tmp/macro-smoke
python3 sim/macro/run.py --regrade /tmp/macro-smoke
```

The record marks its grading checkout as modified. The README files of the
same change were not yet committed when it was written, and the grader was the
committed one.

On a dedicated host, one deck can run locally. It needs about 16 minutes and
more than 2 GB of memory.

```sh
python3 sim/macro/run.py --only smoke --backend local
```

Hermetic tests of the stimulus, grader and verdict are in
[`../test_macro.py`](../test_macro.py).

## Not covered

- Wire resistance and capacitance of the bitlines, word lines and control
  nets. Nothing here stands for full-array extracted loading.
- Any PVT point but nominal, device mismatch, and timing: `t_AA`, setup, hold,
  cycle time and pulse widths are not graded.
- The other 254 addresses, other data patterns and the functional suite of the
  `f_MAX` row. The [structural trace](../../design/README.md#256--32-macro)
  covers the address map without simulation.
- Power, energy and the model voltage ranges.
