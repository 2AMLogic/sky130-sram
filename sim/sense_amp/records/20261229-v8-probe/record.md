# Mismatch-term probe for all five process sections (issue #48)

**Probe only. No offset draw is in this record and no point is graded here.**
The 19 remaining points of issue #48 have not been run: the fleet refused their
launches (instance and vCPU caps) until the builder's time ran out.

`results-P.json.gz` is the collected `showmod` probe (15 decks). It passes
`run.verify_probe` for all 21 points, so it can gate a graded build with
`--probe-results`, provided the netlist, PDK and simulator are unchanged.

| Section | Geometry | Parameters that move |
|---|---|---|
| `tt_mm` | n065 | `toxe`, `toxp`, `voff`, `vth0` |
| `tt_mm` | n2 | `toxe`, `toxp`, `voff`, `vth0` |
| `tt_mm` | n8 | `toxe`, `toxp`, `voff`, `vth0` |
| `tt_mm` | p1 | `nfactor`, `toxe`, `toxp`, `vth0` |
| `tt_mm` | p2 | `nfactor`, `toxe`, `toxp`, `vth0` |
| `tt_mm` | p3 | `nfactor`, `toxe`, `toxp`, `vth0` |
| `ss_mm` | n065 | `toxe`, `toxp`, `voff`, `vth0` |
| `ss_mm` | n2 | `toxe`, `toxp`, `voff`, `vth0` |
| `ss_mm` | n8 | `toxe`, `toxp`, `voff`, `vth0` |
| `ss_mm` | p1 | `nfactor`, `toxe`, `toxp`, `vth0` |
| `ss_mm` | p2 | `nfactor`, `toxe`, `toxp`, `vth0` |
| `ss_mm` | p3 | `nfactor`, `toxe`, `toxp`, `vth0` |
| `ff_mm` | n065 | `toxe`, `toxp`, `voff`, `vth0` |
| `ff_mm` | n2 | `toxe`, `toxp`, `voff`, `vth0` |
| `ff_mm` | n8 | `toxe`, `toxp`, `voff`, `vth0` |
| `ff_mm` | p1 | `nfactor`, `toxe`, `toxp`, `vth0` |
| `ff_mm` | p2 | `nfactor`, `toxe`, `toxp`, `vth0` |
| `ff_mm` | p3 | `nfactor`, `toxe`, `toxp`, `vth0` |
| `sf_mm` | n065 | `toxe`, `toxp`, `voff`, `vth0` |
| `sf_mm` | n2 | `toxe`, `toxp`, `voff`, `vth0` |
| `sf_mm` | n8 | `toxe`, `toxp`, `voff`, `vth0` |
| `sf_mm` | p1 | `nfactor`, `toxe`, `toxp`, `vth0` |
| `sf_mm` | p2 | `nfactor`, `toxe`, `toxp`, `vth0` |
| `sf_mm` | p3 | `nfactor`, `toxe`, `toxp`, `vth0` |
| `fs_mm` | n065 | `toxe`, `toxp`, `voff`, `vth0` |
| `fs_mm` | n2 | `toxe`, `toxp`, `voff`, `vth0` |
| `fs_mm` | n8 | `toxe`, `toxp`, `voff`, `vth0` |
| `fs_mm` | p1 | `nfactor`, `toxe`, `toxp`, `vth0` |
| `fs_mm` | p2 | `nfactor`, `toxe`, `toxp`, `vth0` |
| `fs_mm` | p3 | `nfactor`, `toxe`, `toxp`, `vth0` |

## Provenance

- PDK on the worker: `open_pdks f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7` (required match).
- Simulator: ngspice-47, binary SHA-256 `8b94cdad49b3cf0e3ff5ce20421ac44e9051e6aa4f1756d1d6144542ac3aaa3c`.
- Batch job: `klt-sim-98a8c5617e37`.
- `design/netlist/sense_amp.spice`: `83a972e2d513ac889f91756abd3a6a578a8d0e35e719f150ca6de6fc58a8f772`
- `sim/sense_amp/probe.py`: `c968e6e18030917f7be90a77607bc1f315a88c89ab5a64a69153ed1004ecb809`

## The fleet simulator changed since the two measured points

The v7 record (`nom`, `slow`) ran on ngspice-47 binary
`b53a1e335ff21d2f323fcc433dc74e6d3f28f8e1004ed3525c8511c3cf784c9e` with worker
`klt` 0.10.0. This probe ran on binary
`8b94cdad49b3cf0e3ff5ce20421ac44e9051e6aa4f1756d1d6144542ac3aaa3c` with worker
`klt` 0.10.9. No offset draw has been compared across the two. A campaign that
merges the v7 draws with new ones should first show that they reproduce, or
re-run all 21 points together.
