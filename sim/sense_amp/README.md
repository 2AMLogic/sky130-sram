# Sense-amplifier offset bench (pre-layout)

Schematic: [`design/sense_amp.sch`](../../design/sense_amp.sch); derived netlist:
[`design/netlist/sense_amp.spice`](../../design/netlist/sense_amp.spice).
`tests/test_sense_amp.py` runs `klt netlist --check` on the pair where `klt`,
`xschem` and sky130A are installed.

| File | What it does |
|---|---|
| `bench.py` | composes one draw's deck and reduces its log |
| `probe.py` | the one-device `showmod` mismatch-term probe |
| `run.py` | builds the `klt sim` deck list and collects the batch results |
| `analyze.py` | grades the draws with `klt yield` and writes the summary |
| `records/` | append-only evidence |

```sh
# 1. probe: build, `klt sim` and collect into probe.json.gz (same commands as below)
python3 -m sim.sense_amp.run build --out sim/sense_amp/_build/p1 --all-points --probe
# 2. graded draws, in a new directory, gated on the verified probe
python3 -m sim.sense_amp.run build --out sim/sense_amp/_build/c1 --all-points \
    --probe-results probe.json.gz \
    --trial base:200 --trial minp@0.10:200 --trial minn@0.10:200
klt sim sim/sense_amp/_build/c1/request.json --wait-for-capacity 600 \
    --require-pdk-match --max-units-per-job 200 \
    -o sim/sense_amp/_build/c1/out --report-out sim/sense_amp/_build/c1/report.json
python3 -m sim.sense_amp.run collect --dir sim/sense_amp/_build/c1 --out results.json.gz
python3 -m sim.sense_amp.analyze --results probe.json.gz --results results.json.gz --out <record directory>
```

One deck is one draw. Its `.control` script alters only DC sources, so the
circuit is parsed once and the draw's mismatch holds for the whole sweep.
Points are the spec's 21 sense points (`run.POINTS`): `nom`
(`tt_mm` / 25 C / 1.80 V) and the 20 extremes `<process>_<m40|125>_<162|195>`,
of which `ss` / 125 C / 1.62 V keeps its earlier label `slow`. `build` has no
default: select distinct points with `--point` (repeatable) or take all of them with
`--all-points`. The probe covers the library sections of the selected points.

The required differential uses the measured `V(BL) − V(BLB)` at 50 % sense
enable. For each baseline draw, the grader interpolates the output zero
crossing between the two pin bracket replays. It adds 10 mV to each signed
6σ tail in the corresponding direction. The ranking is provisional for pilots
and incomplete draws. Fewer than two usable pin thresholds leave the estimate
unavailable. The trial grades and `klt yield` sample files use the source sweep
as in v7.

In `summary.json`, a control's `fails` is true when its matching tail's
sigma-to-spec lower bound is below 6, false when it reaches 6, and null
when the bound is unavailable. The `sample_size` verdict is independent.

`set num_threads=1` is required: on a loaded host ngspice's default OpenMP
threads spin, and one 8 ns transient of this circuit took 58 s instead of 0.3 s.

## Records

| Record | What it shows |
|---|---|
| [`records/20261229-v6/record.md`](records/20261229-v6/record.md) | the committed sizing at the nominal and slow points, with negative controls. Offset statistics stand; its ±10 mV decision check set the overdrive at the source, not at `BL`/`BLB` (above 10 mV on at least one retained draw), so its decision verdict is retracted in the record itself |
| [`records/20261229-v7-overdrive/record.md`](records/20261229-v7-overdrive/record.md) | the decision check re-run with the overdrive bounded at `BL`/`BLB`, two points, baseline and both controls: all 2,000 draws pass both polarities; offset statistics equal v6's |
| [`records/20261229-v8-probe/record.md`](records/20261229-v8-probe/record.md) | the mismatch-term probe for all five process sections; no offset draws |
| [`records/sizing-exploration/`](records/sizing-exploration/) | 40-draw comparison of candidate sizings (not gradeable) |
| [`records/sizing0-partial/`](records/sizing0-partial/) | the first-drawn sizing: sigma above 15 mV, run stopped part way |
