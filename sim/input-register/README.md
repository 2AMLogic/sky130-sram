# input-register: setup, hold and clock pulse width

Pre-layout characterization of the sampled-input path: the internal clock
buffer and one input register, [`design/input_path.sch`](../../design/input_path.sch).
It does not close a post-layout spec row. Full-macro timing closure needs
extracted evidence or a validated reduction (#4).

## Circuit under test

- `clock_buffer`: two inverters (non-inverting), external `CLK` to the
  internal net `CLKI`.
- `input_register`: a two-inverter data delay (L = 0.4 µm), two local clock
  inverters, a transmission-gate master-slave latch pair and an output
  driver. It captures on the rising edge of `CLKI`. The data delay offsets
  the clock path's insertion delay so that hold stays small against the
  external `CLK`.

## Loads

- **Clock net (46 register clock inputs).** One observed register plus a
  second `input_register` instance with `m=45`, its D held at 0. A register's
  clock pin is only the gate of its first local inverter. That inverter and
  everything it drives switch on every clock edge regardless of data, so a
  replica with static D presents the same load as a register that is
  capturing data. Clock wiring resistance and capacitance are **not**
  modelled.
  Check of the lumped instance (one local run at `tt` / 25 °C / 1.80 V with 45
  separate replica instances, `compose_deck(..., replicas_explicit=True)`):
  clock-to-Q 0.43226 / 0.44861 ns (D rise / fall) and `CLK` to `CLKI`
  0.20964 ns in both forms.
- **Q load (assumption).** 27.56 fF lumped on the observed Q, the load
  DR-0001 uses for its reference register. The real Q fanout (decoder, write
  driver) is not designed yet. The replicas' Q pins are unloaded.

## Stimulus and criterion

D and the external `CLK` are ideal sources with 0.47 ns linear rail-to-rail
ramps (0.282 ns from 20 % to 80 %). All times are between 50 % crossings.
Transient step 2 ps; search grid 10 ps.

A trial **passes** when all of these hold:

1. before the graded edge, Q is within 10 % of VDD of the opposite rail;
2. at the settling check time, Q is within 10 % of VDD of the new value;
3. Q crosses 50 % in the right direction, and that clock-to-Q is at most
   1.10 times the reference value.

The reference value is the clock-to-Q with 2 ns setup, for the same PVT point
and D direction.

| Measurement | Clock (50 % midpoints, ns) | D | Q checked at | Search value |
|---|---|---|---|---|
| setup | rise 3, fall 8, rise 13 (10 ns, 50 %) | opposite value first; switches to the new value at `13 − s` | 15.9 ns | `s`, signed |
| hold | same | switches to the new value at 10, back at `13 + h` | 15.9 ns | `h`, signed |
| min high pulse | rise 3, fall 8, rise 13, fall `13 + w` | switches to the new value at 10, then static | 15.9 ns | `w` |
| min low pulse | rise 3, fall 8, rise `8 + w`, then high | switches to the new value at 5.5 (in the preceding high phase), then static | `8 + w + 2.9` ns | `w` |

The phase opposite the measured pulse is 5 ns. A pulse narrower than one ramp
(0.47 ns) keeps the same edge slope and turns back before reaching the other
rail, so its width is still the distance between the 50 % points.

Search ranges are −0.50 to +1.00 ns (setup), ±0.80 ns (hold) and 0.01 to
1.50 ns (pulse widths). For each constraint and direction the deck first checks that both ends of the
search range give the expected verdict, then bisects to an adjacent
failing/passing pair. A range whose ends do not is reported `OPEN`, as is a
simulator error or a missing result.

**Negative control.** After bisection the deck re-runs the last failing point
(one grid step into the failing region) and the first passing point from
scratch. The same criterion must reject the first and accept the second. It
also samples 5 steps either side of each boundary; a verdict that
contradicts the bracket is reported as non-monotonic.

Each point's value for a constraint is the larger (worse) passing value of
the two D directions.

## Reproduce

Needs klt, xschem, ngspice ≥ 47 (on the fleet), the PDK revision pinned in
[`../toolchain.json`](../toolchain.json) under `$PDK_ROOT` or `~/.ciel`, and
batch-fleet submit access. From the repository root:

```
python3 sim/input-register/testbench/run.py run --record
```

It checks the committed netlist against the schematics, writes 45 decks,
submits them as a `klt sim` deck-list request (15 decks per job) with
`--backend batch --require-pdk-match`, prints every bracket and the
negative-control verdict per point, and appends
`records/<id>.{md,json}`, a netlist snapshot and `corners/<id>/`. It exits 1
if any result is open. Drop `--record` to print without recording, and add
`--points ss_125c_1.62v` (comma-separated) for a subset.

The retained decks in `corners/<record-id>/` name the model library as
`$PDK_ROOT/...`, which `klt sim` expands. A single deck can be replayed with a
one-entry deck-list request and `--backend local`.

## Regenerate the netlist

```
klt netlist design/input_path.sch -o design/netlist/input_path.spice \
  --rcfile design/xschemrc --block --canonical-wrap --relative-paths
```

Add `--check` to verify the committed file instead of writing it.

## Records

| Record | Status |
|---|---|
| [`20261229-050441-9edc419`](records/20261229-050441-9edc419.md) | 45 of 45 points; current |
| [`20261229-042803-00c966b`](records/20261229-042803-00c966b.md) | failed run: batch job hit its 3600 s ceiling, every result open; superseded |
