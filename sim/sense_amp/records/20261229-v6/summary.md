| Point | Trial | N | unres. | mean mV | sigma mV | +6σ mV (95 % bound) | −6σ mV (95 % bound) | upper: σ-to-spec lower bound | lower: σ-to-spec lower bound | wrong +/− | worst decision +/− ps |
|---|---|---:|---:|---:|---:|---|---|---|---|---|---|
| nom | base | 200 | 0 | -0.38 | 8.48 | +50.53 (+55.66) | -51.28 (-56.41) | 9.60 (sufficient) pass | 9.52 (sufficient) pass | 0/0 | 409/362 |
| nom | minn-10 | 200 | 0 | -8.62 | 8.63 | +43.17 (+48.40) | -60.41 (-65.64) | 10.29 (sufficient) pass | 8.49 (sufficient) pass | 0/0 | 408/360 |
| nom | minn-45 | 200 | 0 | -64.65 | 9.54 | -7.40 (-1.63) | -121.90 (-127.68) | 14.61 (sufficient) pass | 2.36 (sufficient) FAIL | 0/0 | 404/358 |
| nom | minp-10 | 200 | 0 | +7.91 | 8.68 | +59.97 (+65.23) | -44.15 (-49.40) | 8.52 (sufficient) pass | 10.17 (sufficient) pass | 0/0 | 408/360 |
| nom | minp-45 | 200 | 0 | +65.06 | 9.20 | +120.24 (+125.80) | +9.88 (+4.31) | 2.41 (sufficient) FAIL | 15.20 (sufficient) pass | 0/0 | 405/357 |
| slow | base | 200 | 0 | -0.70 | 8.47 | +50.12 (+55.25) | -51.53 (-56.66) | 9.65 (sufficient) pass | 9.50 (sufficient) pass | 0/0 | 738/644 |
| slow | minn-10 | 200 | 0 | -12.72 | 8.62 | +39.01 (+44.23) | -64.45 (-69.67) | 10.74 (sufficient) pass | 8.07 (sufficient) pass | 0/0 | 737/642 |
| slow | minn-45 | 200 | 0 | -75.28 | 9.77 | -16.64 (-10.72) | -133.92 (-139.84) | 15.24 (sufficient) pass | 1.30 (insufficient) FAIL | 0/0 | 729/636 |
| slow | minp-10 | 200 | 0 | +11.33 | 8.67 | +63.35 (+68.60) | -40.69 (-45.94) | 8.17 (sufficient) pass | 10.53 (sufficient) pass | 0/0 | 736/641 |
| slow | minp-45 | 200 | 0 | +73.83 | 9.33 | +129.80 (+135.45) | +17.86 (+12.22) | 1.51 (insufficient) FAIL | 15.83 (sufficient) pass | 0/0 | 730/635 |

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
