| Point | Trial | N | unres. | mean mV | sigma mV | +6σ mV (95 % bound) | −6σ mV (95 % bound) | upper: σ-to-spec lower bound | lower: σ-to-spec lower bound | wrong +/− | worst decision +/− ps |
|---|---|---:|---:|---:|---:|---|---|---|---|---|---|
| nom | base | 200 | 0 | -0.38 | 8.48 | +50.53 (+55.66) | -51.28 (-56.41) | 9.60 (sufficient) pass | 9.52 (sufficient) pass | 0/0 | 410/363 |
| nom | minn-10 | 200 | 0 | -8.62 | 8.63 | +43.17 (+48.40) | -60.41 (-65.64) | 10.29 (sufficient) pass | 8.49 (sufficient) pass | 0/0 | 409/362 |
| nom | minn-45 | 200 | 0 | -64.65 | 9.54 | -7.40 (-1.63) | -121.90 (-127.68) | 14.61 (sufficient) pass | 2.36 (sufficient) FAIL | 0/0 | 405/359 |
| nom | minp-10 | 200 | 0 | +7.91 | 8.68 | +59.97 (+65.23) | -44.15 (-49.40) | 8.52 (sufficient) pass | 10.17 (sufficient) pass | 0/0 | 409/361 |
| nom | minp-45 | 200 | 0 | +65.06 | 9.20 | +120.24 (+125.80) | +9.88 (+4.31) | 2.41 (sufficient) FAIL | 15.20 (sufficient) pass | 0/0 | 406/358 |
| slow | base | 200 | 0 | -0.70 | 8.47 | +50.12 (+55.25) | -51.53 (-56.66) | 9.65 (sufficient) pass | 9.50 (sufficient) pass | 0/0 | 740/646 |
| slow | minn-10 | 200 | 0 | -12.72 | 8.62 | +39.01 (+44.23) | -64.45 (-69.67) | 10.74 (sufficient) pass | 8.07 (sufficient) pass | 0/0 | 739/644 |
| slow | minn-45 | 200 | 0 | -75.28 | 9.77 | -16.64 (-10.72) | -133.92 (-139.84) | 15.24 (sufficient) pass | 1.30 (insufficient) FAIL | 0/0 | 730/638 |
| slow | minp-10 | 200 | 0 | +11.33 | 8.67 | +63.35 (+68.60) | -40.69 (-45.94) | 8.17 (sufficient) pass | 10.53 (sufficient) pass | 0/0 | 738/643 |
| slow | minp-45 | 200 | 0 | +73.83 | 9.33 | +129.80 (+135.45) | +17.86 (+12.22) | 1.51 (insufficient) FAIL | 15.83 (sufficient) pass | 0/0 | 732/637 |

Decision checks by polarity (overdrive at `BL`/`BLB` against every threshold in the pin bracket; failures by cause):

| Point | Trial | Polarity | overdrive mV | failed | causes |
|---|---|---|---|---:|---|
| nom | base | pos | 9.401 to 9.519 | 0 | - |
| nom | base | neg | 9.401 to 9.520 | 0 | - |
| nom | minn-10 | pos | 9.401 to 9.518 | 0 | - |
| nom | minn-10 | neg | 9.399 to 9.518 | 0 | - |
| nom | minn-45 | pos | 9.401 to 9.516 | 0 | - |
| nom | minn-45 | neg | 9.390 to 9.514 | 0 | - |
| nom | minp-10 | pos | 9.401 to 9.518 | 0 | - |
| nom | minp-10 | neg | 9.400 to 9.519 | 0 | - |
| nom | minp-45 | pos | 9.399 to 9.516 | 0 | - |
| nom | minp-45 | neg | 9.389 to 9.514 | 0 | - |
| slow | base | pos | 9.429 to 9.534 | 0 | - |
| slow | base | neg | 9.428 to 9.533 | 0 | - |
| slow | minn-10 | pos | 9.427 to 9.533 | 0 | - |
| slow | minn-10 | neg | 9.426 to 9.533 | 0 | - |
| slow | minn-45 | pos | 9.426 to 9.531 | 0 | - |
| slow | minn-45 | neg | 9.418 to 9.537 | 0 | - |
| slow | minp-10 | pos | 9.428 to 9.533 | 0 | - |
| slow | minp-10 | neg | 9.427 to 9.533 | 0 | - |
| slow | minp-45 | pos | 9.425 to 9.529 | 0 | - |
| slow | minp-45 | neg | 9.420 to 9.535 | 0 | - |

Active mismatch terms (`showmod`, parameters that move off the mismatch-off section or between two seeds):

- `tt_mm` n065: `toxe`, `toxp`, `voff`, `vth0`
- `tt_mm` n2: `toxe`, `toxp`, `voff`, `vth0`
- `tt_mm` n8: `toxe`, `toxp`, `voff`, `vth0`
- `tt_mm` p1: `nfactor`, `toxe`, `toxp`, `vth0`
- `tt_mm` p2: `nfactor`, `toxe`, `toxp`, `vth0`
- `tt_mm` p3: `nfactor`, `toxe`, `toxp`, `vth0`
- `ss_mm` n065: `toxe`, `toxp`, `voff`, `vth0`
- `ss_mm` n2: `toxe`, `toxp`, `voff`, `vth0`
- `ss_mm` n8: `toxe`, `toxp`, `voff`, `vth0`
- `ss_mm` p1: `nfactor`, `toxe`, `toxp`, `vth0`
- `ss_mm` p2: `nfactor`, `toxe`, `toxp`, `vth0`
- `ss_mm` p3: `nfactor`, `toxe`, `toxp`, `vth0`
