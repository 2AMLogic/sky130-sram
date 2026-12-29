# Sense-amplifier decision check with the overdrive bounded at BL/BLB (issue #31)

**Pre-layout.** Schematic netlist, no parasitics, an assumed 65 fF bitline.
This closes no spec row, and the decision times are not a `t_AA` verdict.
Two of the 21 statistical points are measured; the other 19, array timing and
spec signoff are separate work.

This record supplies the decision verdict that
[`../20261229-v6/record.md`](../20261229-v6/record.md) retracted. It does not
reinstate v6's decision counts or times, which stay withdrawn. The sizing and
netlist are unchanged.

## Result

**Every baseline decision passes at both points.** With the output preloaded to
the opposite state, all 200 draws per point switch correctly in both
directions with 9.40 to 9.53 mV of overdrive at `BL`/`BLB`, against every
threshold in the draw's measured pin bracket (limit: above 0, at most 10 mV).
The four narrowed-input trials pass it too. Over all 2,000 draws and both
polarities there are no failures, with overdrive from 9.389 to 9.537 mV.

| Point | Trial | Polarity | N | overdrive mV | failed | worst decision ps |
|---|---|---|---:|---|---:|---:|
| nom | base | pos | 200 | 9.401 to 9.519 | 0 | 410 |
| nom | base | neg | 200 | 9.401 to 9.520 | 0 | 363 |
| nom | minp-10 | pos | 200 | 9.401 to 9.518 | 0 | 409 |
| nom | minp-10 | neg | 200 | 9.400 to 9.519 | 0 | 361 |
| nom | minn-10 | pos | 200 | 9.401 to 9.518 | 0 | 409 |
| nom | minn-10 | neg | 200 | 9.399 to 9.518 | 0 | 362 |
| nom | minp-45 | pos | 200 | 9.399 to 9.516 | 0 | 406 |
| nom | minp-45 | neg | 200 | 9.389 to 9.514 | 0 | 358 |
| nom | minn-45 | pos | 200 | 9.401 to 9.516 | 0 | 405 |
| nom | minn-45 | neg | 200 | 9.390 to 9.514 | 0 | 359 |
| slow | base | pos | 200 | 9.429 to 9.534 | 0 | 740 |
| slow | base | neg | 200 | 9.428 to 9.533 | 0 | 646 |
| slow | minp-10 | pos | 200 | 9.428 to 9.533 | 0 | 738 |
| slow | minp-10 | neg | 200 | 9.427 to 9.533 | 0 | 643 |
| slow | minn-10 | pos | 200 | 9.427 to 9.533 | 0 | 739 |
| slow | minn-10 | neg | 200 | 9.426 to 9.533 | 0 | 644 |
| slow | minp-45 | pos | 200 | 9.425 to 9.529 | 0 | 732 |
| slow | minp-45 | neg | 200 | 9.420 to 9.535 | 0 | 637 |
| slow | minn-45 | pos | 200 | 9.426 to 9.531 | 0 | 730 |
| slow | minn-45 | neg | 200 | 9.418 to 9.537 | 0 | 638 |

The times are 50 % sense enable to 50 % `DOUT`, worst of 200 draws.
No draw in any trial had a missing threshold, an invalid overdrive span, a
wrong or unresolved transition, or a missing measurement.
Full tables: [`summary.md`](summary.md), `summary.json`.

### Corrected slow baseline draw 000

`ss_mm`, 125 C, 1.62 V, seed 1567798974.

| Quantity | Positive | Negative |
|---|---:|---:|
| Source differential (mV) | +11.258 | -7.645 |
| `d = V(BL) - V(BLB)` at 50 % SAE (mV) | +11.297 | -7.662 |
| Overdrive over the pin bracket (mV) | 9.431 to 9.528 | 9.431 to 9.528 |
| `DOUT` | 0 to 1 | 1 to 0 |
| Decision time (ps) | 711 | 611 |

Threshold bracket: source +1.758 to +1.855 mV, pins +1.769 to +1.866 mV.
`vth` of `MINP` / `MINN` is 0.851963 / 0.851544 V before and after the sweep.
Deck: [`sample-slow-base-000.spice`](sample-slow-base-000.spice); reduced log:
[`sample-slow-base-000.log.txt`](sample-slow-base-000.log.txt).

### Note on the v6 retraction figure

v6 says the pin overdrive on this draw was "about +11.8 mV". That number
matches the pin *differential* `d`, not the overdrive above the threshold.
The old 10 mV source step put the source at +11.758 mV; with the +0.039 mV
source-to-pin shift measured here at the nearby +11.258 mV, `d` would have been
about +11.80 mV and the overdrive about 9.93 to 10.03 mV. This is inferred;
the old deck was not re-run. It still exceeds the limit at one end of the
bracket, so the retraction stands.

## Offset and negative control against v6

Same per-corner `klt yield` gates: tails within ±90 mV assuming 100 mV
delivered, sample sigma ≤ 15 mV, 95 % lower sigma-to-spec ≥ 6 on both sides,
and a `sufficient` sample-size verdict.

| Point | Trial | mean mV | sigma mV | upper / lower σ-to-spec lower bound | gate | v6 (mean, sigma, bounds, gate) |
|---|---|---:|---:|---|---|---|
| nom | base | -0.38 | 8.48 | 9.60 / 9.52 | pass | -0.38, 8.48, 9.60 / 9.52, pass |
| nom | minp-10 | +7.91 | 8.68 | 8.52 / 10.17 | pass | +7.91, 8.68, 8.52 / 10.17, pass |
| nom | minn-10 | -8.62 | 8.63 | 10.29 / 8.49 | pass | -8.62, 8.63, 10.29 / 8.49, pass |
| nom | minp-45 | +65.06 | 9.20 | 2.41 / 15.20 | FAIL | +65.06, 9.20, 2.41 / 15.20, FAIL |
| nom | minn-45 | -64.65 | 9.54 | 14.61 / 2.36 | FAIL | -64.65, 9.54, 14.61 / 2.36, FAIL |
| slow | base | -0.70 | 8.47 | 9.65 / 9.50 | pass | -0.70, 8.47, 9.65 / 9.50, pass |
| slow | minp-10 | +11.33 | 8.67 | 8.17 / 10.53 | pass | +11.33, 8.67, 8.17 / 10.53, pass |
| slow | minn-10 | -12.72 | 8.62 | 10.74 / 8.07 | pass | -12.72, 8.62, 10.74 / 8.07, pass |
| slow | minp-45 | +73.83 | 9.33 | 1.51 / 15.83 | FAIL | +73.83, 9.33, 1.51 / 15.83, FAIL |
| slow | minn-45 | -75.28 | 9.77 | 15.24 / 1.30 | FAIL | -75.28, 9.77, 15.24 / 1.30, FAIL |

**No discrepancy.** All 2,000 seeds and source threshold brackets equal v6's
draw for draw. The baseline passes at both points; the 10 % reduction does not
fail; the 45 % reduction fails its matching tail at both points. At the slow
point the failing tails of the 45 % controls carry an `insufficient`
sample-size verdict, as in v6; they are control failures, not passes that
depend on sample size.

## Bench conditions

As in [`../20261229-v6/record.md`](../20261229-v6/record.md) (bitlines,
common mode, sense-enable edge, load, threshold bisection, seeds), except the
decision check, which is the bench now described in
[`../../README.md`](../../README.md) and `bench.py`:

- Points: `tt_mm` / 25 C / 1.80 V (nom) and `ss_mm` / 125 C / 1.62 V (slow).
- The source is set 9.5 mV beyond the bracket. `V(BL) - V(BLB)` is measured at
  50 % sense enable for both bracket replays and both checks, and the 0 to
  10 mV limit is applied to those values.
- Each check starts from a sense cycle at the opposite ±0.4 V.
- Seeds: `derive_seed(20261215, <corner id>, index)`, index 0..199, shared by
  all trials at a point. Each draw's seed and deck SHA-256 are in `results-*`.
- Fixed mismatch: every draw is one ngspice process with no `reset`. It records
  both input devices' `vth` before and after (required identical) and repeats
  the two bracket points at the end (required to decide opposite ways). Both
  are stored per draw as `vth` and `repeat`.

## Provenance

- PDK: sky130A, `open_pdks f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7`, required
  match with `sim/toolchain.json` on every campaign job.
- Simulator: ngspice-47 (binary SHA-256
  `b53a1e335ff21d2f323fcc433dc74e6d3f28f8e1004ed3525c8511c3cf784c9e`),
  fleet worker `klt` 0.10.0; submitting client `klt`
  0.10.15.dev961+ged0128f4ade4. Grading: `klt yield` 0.10.0.
- Batch jobs, one per trial: A (`base`) `klt-sim-f45a702c5259`,
  B (`minp@0.10`) `klt-sim-b79ca94e6d16`, C (`minn@0.10`)
  `klt-sim-088311a312fd`, D (`minp@0.45`) `klt-sim-392d13a40bea`,
  E (`minn@0.45`) `klt-sim-b4194d17d701`.
- Mismatch-term probe: **not re-run**. `results-P.json.gz` copies the probe
  entries of v6 job `klt-sim-897fe1d84bbc` (same PDK revision, simulator binary
  and netlist); it also gated these builds.
- Source SHA-256 (repository at `a32bdf6` plus this record's change, which adds
  the per-polarity tables to `analyze.py` and tightens its decision pass):
  - `design/sense_amp.sch`: `08768c40a0e7da918ad8f92fb785773f4f5624079f91e22bd663005c3cf8d64b`
  - `design/netlist/sense_amp.spice`: `83a972e2d513ac889f91756abd3a6a578a8d0e35e719f150ca6de6fc58a8f772`
  - `sim/sense_amp/bench.py`: `0153538c434f25760dd570436f9cd81f7343a26d5e0031eb061d46c3cb9fb8d1`
  - `sim/sense_amp/probe.py`: `c968e6e18030917f7be90a77607bc1f315a88c89ab5a64a69153ed1004ecb809`
  - `sim/sense_amp/run.py`: `8324a53c5d9a2479e1615c3ef8cb4f12f677a5953880d279e7c00ed5ac5be36b`
  - `sim/sense_amp/analyze.py`: `cf9b21c890a0887ad24ad07815db6e6cf90584bd54319eecafe91c1048bbe53f`
  - `sim/harness/sram_graders.py`: `0a1be3524e2ed85b40cfd20fdd36e68fcfdaf3f6761f8e2f564239a6348135fe`
  - `sim/harness/montecarlo.py`: `11659e816e71fb0b94df3399cf6f43cf7d741d02823cd48c9b9878ea5315eb34`
  - `sim/harness/corners.py`: `a39d9bb99597c8f64fecaa99e7d919c00ff3e9332edc90a7a0f27031900e8569`

The `analyze.py` digest is the grader merged with this record (commit
`7e2108c`). The campaign commit `c7c636f` holds the earlier version
(`4a5ec4e45b4580973fcd55ecab2660c8efe9b879eaaef7d90f857f9a28aea61b`). The
merged grader counts a polarity as passed only with a resolved threshold, a
finite measured overdrive interval with 0 < low ≤ high ≤ 10 mV, a finite
decision time above 0 and at most 2.85 ns, and a true check flag (the
transition). All generated files here reproduce under it byte for byte.

Added later (issue #48): `analyze.py` now also writes a required bitline
difference and a control table. The files here were generated before those
existed and are unchanged. A regeneration with the current source therefore
differs from them by two added keys in `summary.json` (`required_differential`,
`controls`) and one appended table in `summary.md`. Use commit `7e2108c` for a
byte-for-byte match of the summaries.

It also changes how v6 regrades. All 4,000 v6 polarity checks report
`missing_measurement`, and every v6 group's combined verdict is `false`, so
v6's committed `summary.json` and `summary.md` no longer regenerate with it.
Its 20 `samples-*` and `yield-*` files still do, byte for byte. This follows
from the v6 retraction; the committed v6 files are unchanged.

To rebuild the 2,000 decks and check them against the draw records (no
simulator runs), from the repository root in Bash. The `--point` options were
added to this command with issue #48, when `build` gained more sense points; at
commit `7e2108c`, omit them.

```bash
set -euo pipefail
scratch=$(mktemp -d)
record=sim/sense_amp/records/20261229-v7-overdrive
python3 -m sim.sense_amp.run build --out "$scratch/build" \
    --point nom --point slow \
    --probe-results "$record"/results-P.json.gz \
    --trial base:200 --trial minp@0.10:200 --trial minn@0.10:200 \
    --trial minp@0.45:200 --trial minn@0.45:200
gzip -dc "$record"/results-{A,B,C,D,E}.json.gz |
    jq -r '.draws[] | [.deck_sha256, .point, .trial, .index] | @tsv' |
    awk '{printf "%s  %s-%s-%03d.spice\n", $1, $2, $3, $4}' |
    LC_ALL=C sort > "$scratch/recorded.sha256"
(cd "$scratch/build/decks" && sha256sum *.spice) |
    LC_ALL=C sort | diff -u "$scratch/recorded.sha256" -
```

The summaries regenerate with:

```bash
python3 -m sim.sense_amp.analyze --out <directory> \
    $(printf -- "--results $record/results-%s.json.gz " P A B C D E)
```
