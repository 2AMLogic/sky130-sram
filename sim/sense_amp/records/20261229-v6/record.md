# Sense-amplifier offset and decision screen, two points (issue #31)

> **Decision verdict retracted (PR #39 review).** The bench that produced this
> record set the `V_OS +/- 10 mV` overdrive at the voltage source, not at
> `BL`/`BLB`. On retained slow draw 000 the pin overdrive was about +11.8 mV,
> above the 10 mV limit. So this record does **not** show that any draw of any
> trial decides correctly within 10 mV of overdrive: the `wrong or unresolved`
> counts, the decision times and the decision part of each `pass` are withdrawn.
> The same applies to those columns in `summary.md` / `summary.json`. The offset
> statistics (mean, sigma, tails, sigma-to-spec) come from the threshold
> bisection, not the decision check, and are kept. The bench also did not clear
> measurements between transients then, and they have not been re-run with the
> bench that does. The decision item of issue #31 is open.

**Pre-layout.** Schematic netlist, no parasitics, an assumed 65 fF bitline.
This closes no spec row, and the decision times are not a `t_AA` verdict.
Two of the 21 statistical points are measured.

## Result

**The unmodified pair passes both tails and the sigma limit at both points.** This is an
offset result only; no decision verdict (see the notice above). Each negative control at a 45 % width reduction
fails its matching tail.

| Point | N | mean mV | sigma mV (≤ 15) | +6σ mV (≤ +90; 95 % bound) | −6σ mV (≥ −90; 95 % bound) | σ-to-spec, 95 % lower bound, upper / lower (≥ 6) | wrong or unresolved | worst decision, + / − (ps) | offset verdict |
|---|---:|---:|---:|---|---|---|---:|---|---|
| nom | 200 | -0.38 | 8.48 | +50.53 (+55.66) | -51.28 (-56.41) | 9.60 / 9.52 | withdrawn | withdrawn | pass |
| slow | 200 | -0.70 | 8.47 | +50.12 (+55.25) | -51.53 (-56.66) | 9.65 / 9.50 | withdrawn | withdrawn | pass |

Both tails also fit the stretch ±60 mV and sigma the stretch 10 mV at these two points.

### Negative control

One input device narrowed, the other at 8 um; same seeds and grading. The reduction
started at 10 %, which does not fail, and was raised to 45 % (chosen from a 6-draw
pilot, [`pilot/summary.md`](pilot/summary.md); 30 % was not graded at 200 draws).

| Point | Device | W um (reduction) | Matching tail | Observed mean ± 6σ mV | Limit mV | σ-to-spec lower bound (≥ 6) | Matching gate |
|---|---|---|---|---:|---:|---:|---|
| nom | `MINP` | 7.2 (10 %) | upper | +59.97 | +90 | 8.52 | passes (reduction too small) |
| nom | `MINP` | 4.4 (45 %) | upper | +120.24 | +90 | 2.41 | FAILS |
| nom | `MINN` | 7.2 (10 %) | lower | -60.41 | -90 | 8.49 | passes (reduction too small) |
| nom | `MINN` | 4.4 (45 %) | lower | -121.90 | -90 | 2.36 | FAILS |
| slow | `MINP` | 7.2 (10 %) | upper | +63.35 | +90 | 8.17 | passes (reduction too small) |
| slow | `MINP` | 4.4 (45 %) | upper | +129.80 | +90 | 1.51 | FAILS |
| slow | `MINN` | 7.2 (10 %) | lower | -64.45 | -90 | 8.07 | passes (reduction too small) |
| slow | `MINN` | 4.4 (45 %) | lower | -133.92 | -90 | 1.30 | FAILS |

The decision check at `V_OS ± 10 mV` is withdrawn for every trial, including these
controls; their failures above are failures of the offset tail gate alone.
Full table, all trials: [`summary.md`](summary.md); `klt yield` reports: `yield-*.json`.

## Limits and their assumption

`d = V(BL) - V(BLB)`. The spec's tail limits are `min(100 mV, D+ - 10 mV)` and
`-min(100 mV, D- - 10 mV)`. `D+` and `D-` are **not measured here**; both are
assumed to be the required minimum of 100 mV, so `mean +/- 6 sigma` is held to
**+/-90 mV**. Sigma (sample standard deviation) is held to 15 mV. The
confidence gate is `klt yield` with `target_sigma: 6`,
`target_sigma_scope: per_corner`: the lower bound of the 95 % interval of
sigma-to-spec must reach 6 against each limit, with a `sufficient` sample-size
verdict at a declared yield CI half-width of 0.01. The "95 % bound" beside each
tail is a normal approximation,
`mean +/- (6 sigma + 1.96 sigma sqrt(1/n + 36/(2(n-1))))`, reported for
information; the gate is the `klt yield` one.

## Points

| Point | Library section | Temperature | Supply |
|---|---|---|---|
| nom | `tt_mm` | 25 C | 1.80 V |
| slow | `ss_mm` | 125 C | 1.62 V |

## Sizing, and why

All L = 0.15 um, one finger, `sky130_fd_pr__{nfet,pfet}_01v8` only.

| Devices | W (um) | Role |
|---|---:|---|
| `MINP`, `MINN` | 8 | input pair (`BL`, `BLB`) |
| `MNC1`, `MNC2` | 8 | cross-coupled NMOS |
| `MPC1`, `MPC2` | 2 | cross-coupled PMOS |
| `MPRE1`..`MPRE4` | 2 | precharge of `outp`, `outn`, `x`, `y` |
| `MTAIL` | 2 | tail |
| `MBS*`, `MBR*` | 0.65 / 1 (n / p) | latch-output inverters |
| `MA*`, `MB*` | 0.65 / 2 | NOR SR latch |
| `MI1*`, `MI2*` | 0.65 / 1, 2 / 3 | `DOUT` buffer |

1. **The first-drawn sizing failed.** Tail 4, input 4, cross 2 (n) and 1 (p),
   precharge 1 um gave sigma 16.4 mV (20 draws, nom) and 18.6 mV (159 draws,
   slow), above the 15 mV limit. The DR-0001 input-pair estimate (about 6 mV
   for this pair) does not include the latch's other devices. The run was
   stopped part way; its draws are in [`../sizing0-partial/`](../sizing0-partial/).
2. **Exploration** (40 draws each, slow point,
   [`../sizing-exploration/exploration.json`](../sizing-exploration/exploration.json)):
   sigma was 16.7 mV with only the tail narrowed (v1), 12.5 and 13.8 mV with a
   longer-channel 8/0.3 input pair (v2, v3), 6.7 and 5.7 mV with a 16 um input
   pair (v4, v5), and 7.8 mV with v6. These are too few draws to grade.
3. **v6 was chosen**: the smallest input pair and tail among the candidates
   under 10 mV, the stretch sigma. No layout area was compared.
4. A separate defect found on the way: with the SR latch's NAND inputs
   directly on `outp`/`outn`, the previous output state moved the threshold by
   more than 10 mV (the opposite-preload decision check failed on a single
   draw). The inverters between the latch and a NOR SR latch remove that
   loading dependence.

## Bench assumptions

- **Bitlines:** 65 fF each to `VSS`. Before enable each is driven through a
  1 kohm switch; the switch opens 0.1 ns before the sense-enable edge, so the
  amplifier's kickback acts on the floating 65 fF (source impedance during
  evaluation: open). No column multiplexer.
- **Input common mode:** the high bitline is at `VDD`, the other at `VDD - |d|`.
- **Sense-enable edge:** 0.1 ns, 0 V to `VDD`, linear.
- **Output:** `DOUT`, the buffered SR-latch output, loaded with 27.56 fF
  (condition A). Threshold search reads the latch nodes `outp - outn` 2.85 ns
  after the 50 % point of sense enable.
- **Sequence in every evaluation:** one sense cycle at a preload differential,
  precharge, then the measured cycle.
- **Threshold:** bisection on `d` over +/-0.4 V, 13 steps, bracket width
  0.098 mV. `V_OS` comes from `harness.sram_graders.sa_offset`. A draw whose
  end points do not resolve 0 and 1 is failed, not dropped.
- **Decision check:** per draw, after preloading the opposite output with
  -/+0.4 V, `d = lo + 10 mV` (positive) and `d = hi - 10 mV` (negative), with
  `[lo, hi]` the measured bracket. This sets the source, not the pins, so the
  overdrive at `BL`/`BLB` was **not** bounded by 10 mV (retracted, see the top).
  `DOUT` must start at the opposite level and end at the expected one. Decision
  time is 50 % sense enable to 50 % `DOUT`.

## One draw, one mismatch

Each draw is one ngspice process whose `.control` script alters only DC
sources (no `reset`), so the circuit is parsed once. Every draw records each
input device's `vth` before and after the sweep (required identical) and
re-runs the final bracket points, 0.098 mV apart, after the whole sweep and the
decision checks (required to decide opposite ways). A draw failing either is
counted as failed.

## Seeds

`harness.montecarlo.derive_seed(20261215, <corner id>, index)`, index 0..199,
corner ids `tt_mm_25c_1.80v` and `ss_mm_125c_1.62v`. Every trial at a point
uses the same seeds. Each draw's seed and deck SHA-256 are in `results-*.json.gz`.

## Active mismatch terms

One-device `showmod` probe of every geometry in the netlist, run with the
campaign (mismatch-off section against two `*_mm` seeds). The probes and the
first statistical draws ran in the same job; the probe did not precede the
exploratory draws of the first sizing.

| Section | Geometry (L = 0.15 um) | Parameters that move |
|---|---|---|
| `tt_mm` | nfet W=0.65 | `toxe`, `toxp`, `voff`, `vth0` |
| `tt_mm` | nfet W=2 | `toxe`, `toxp`, `voff`, `vth0` |
| `tt_mm` | nfet W=8 | `toxe`, `toxp`, `voff`, `vth0` |
| `tt_mm` | pfet W=1 | `nfactor`, `toxe`, `toxp`, `vth0` |
| `tt_mm` | pfet W=2 | `nfactor`, `toxe`, `toxp`, `vth0` |
| `tt_mm` | pfet W=3 | `nfactor`, `toxe`, `toxp`, `vth0` |
| `ss_mm` | nfet W=0.65 | `toxe`, `toxp`, `voff`, `vth0` |
| `ss_mm` | nfet W=2 | `toxe`, `toxp`, `voff`, `vth0` |
| `ss_mm` | nfet W=8 | `toxe`, `toxp`, `voff`, `vth0` |
| `ss_mm` | pfet W=1 | `nfactor`, `toxe`, `toxp`, `vth0` |
| `ss_mm` | pfet W=2 | `nfactor`, `toxe`, `toxp`, `vth0` |
| `ss_mm` | pfet W=3 | `nfactor`, `toxe`, `toxp`, `vth0` |

## Provenance

- PDK: sky130A, `open_pdks f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7` on the worker (required match with the pin in `sim/toolchain.json`).
- Simulator: ngspice-47 (binary SHA-256 `b53a1e335ff21d2f323fcc433dc74e6d3f28f8e1004ed3525c8511c3cf784c9e`), fleet worker `klt` 0.10.0.
- Grading: `klt yield` 0.10.0 (`signoff/klt-version`).
- Library: `libs.tech/ngspice/sky130.lib.spice`, sections `tt_mm` and `ss_mm`.
- Batch jobs: A `klt-sim-897fe1d84bbc`, B `klt-sim-1c9fe3e34452`, C `klt-sim-eb6a50bf5176`, D `klt-sim-610ebe288e23`, E `klt-sim-fa40b34dcc4a`.
- Trials A–E used the pre-fix bench preserved at `7bef0f21242043324da6bd5294baaf5f41b2db5e`.
  The SHA-256 digests below identify the sources used for this record.
  Commit `80bdb6b` subsequently changed `bench.py`, `run.py` and `analyze.py`.
  - `design/sense_amp.sch`: `08768c40a0e7da918ad8f92fb785773f4f5624079f91e22bd663005c3cf8d64b`
  - `design/netlist/sense_amp.spice`: `83a972e2d513ac889f91756abd3a6a578a8d0e35e719f150ca6de6fc58a8f772`
  - `sim/sense_amp/bench.py`: `f355c51c27e285a5cb3fd29f3f5fa1e0e4fbc46d497af122aabc3e51ed08840e`
  - `sim/sense_amp/probe.py`: `c968e6e18030917f7be90a77607bc1f315a88c89ab5a64a69153ed1004ecb809`
  - `sim/sense_amp/run.py`: `e8d095e88a0a184fec8e89684c5836e43bd862142140101f1a71d4eb3e5cd480`
  - `sim/sense_amp/analyze.py`: `ea6012ac0dc6c8f41518c44ade318f1ad54ee0db9502bbd10ab926f8e6ba0ec5`
  - `sim/harness/sram_graders.py`: `0a1be3524e2ed85b40cfd20fdd36e68fcfdaf3f6761f8e2f564239a6348135fe`
  - `sim/harness/montecarlo.py`: `11659e816e71fb0b94df3399cf6f43cf7d741d02823cd48c9b9878ea5315eb34`
  - `sim/harness/corners.py`: `a39d9bb99597c8f64fecaa99e7d919c00ff3e9332edc90a7a0f27031900e8569`

The retained slow draw 000 is in `sample-slow-base-000.spice` with its reduced
log in `sample-slow-base-000.log.txt`. To reproduce all 2,000 deck files and
check their SHA-256 digests against the draw records, run this from the
repository root in Bash. It uses `run.py build` and its seed schedule from
the producing revision. Deck generation runs locally without a simulator.

```bash
set -euo pipefail
scratch=$(mktemp -d)
git archive 7bef0f21242043324da6bd5294baaf5f41b2db5e sim design | tar -x -C "$scratch"
(cd "$scratch" && python3 -m sim.sense_amp.run build --out build \
    --trial base:200 --trial minp@0.10:200 --trial minn@0.10:200 \
    --trial minp@0.45:200 --trial minn@0.45:200)

record=sim/sense_amp/records/20261229-v6
gzip -dc "$record"/results-{A,B,C,D,E}.json.gz |
    jq -r '.draws[] | [.deck_sha256, .point, .trial, .index] | @tsv' |
    awk '{printf "%s  %s-%s-%03d.spice\n", $1, $2, $3, $4}' |
    LC_ALL=C sort > "$scratch/recorded.sha256"
(cd "$scratch/build/decks" && sha256sum *.spice) |
    LC_ALL=C sort | diff -u "$scratch/recorded.sha256" -
```
