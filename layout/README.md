# Bitcell layout

Reuse the compiler's 6T transistor geometry and schematic netlist. The candidate
pull-down, access and pull-up widths are 0.84, 0.42 and 0.42 µm, all at
L = 0.15 µm. The local wrappers provide tap enclosures, a substrate contact,
word-line access and continuous array wiring. The two files in
`bitcell/upstream/` are byte-for-byte copies from
`2AMLogic/sky130-sram-compiler` at
`93d4e74f08595a8492f1d399eb85dffc21e0b37c` (Apache-2.0).
[Upstream cell and xschem source](https://github.com/2AMLogic/sky130-sram-compiler/tree/93d4e74f08595a8492f1d399eb85dffc21e0b37c/design/bitcell)

| Upstream file | SHA-256 checked before verification |
|---|---|
| `bitcell_6t.gds` | `1890ea99a7c2e4cade2e00223dd6aa36ca0590492335093707c9f68ed3fea309` |
| `netlist/bitcell_6t.spice` | `a283a8edd5f9ed027c79a285e638f648e02bae7b9520777f62102992d7dfee80` |

The source well ends flush with the n+ tap. That produces one
`tap.enclosed.nwell.1` violation under this repository's curated deck.
The wrappers enclose the tap with n-well and implant, widen it around the
contact for native rule `licon.7`, and tie a p+ substrate tap to VSS.
[Source DRC](bitcell/records/2026-12-29/upstream.curated.json.gz)

## Tiling and measured footprint

The 4×4 layout reflects successive columns about Y and successive rows about
X, on a 5.380 × 2.050 µm pitch. Each column has a continuous n-well with a
VDD-connected n+ tap in every leaf. One substrate tap serves the 16 cells.
BL and BLB run vertically on M1. Short poly bridges join adjacent word-line
segments, with one contacted M2 pin per row. The M2 VDD strap and M3 VSS rail
connect the columns. LVS uses only top-level port labels and compares the
extracted geometry with the row and column connections in the reference.
[Layout generator](bitcell/generate.py) · [SPICE reference](bitcell/reference.spice)

| Verified GDS | Bounding box (µm) | Area (µm²) | µm²/bit | Below 21.97 by (µm²/bit) |
|---|---:|---:|---:|---:|
| [Tapped single cell](bitcell/tapped_1x1.gds) | 7.115 × 2.410 | 17.14715 | 17.14715 | 4.82285 |
| [Mirrored 4×4](bitcell/tapped_4x4.gds) | 23.255 × 8.560 | 199.0628 | 12.441425 | 9.528575 |

Area is the full top-cell bounding box divided by stored bits. It includes
both tap types, row and column spacing, port landings and supply routing.
The 21.97 µm²/bit ceiling applies to the finished macro, including its
periphery. Full-array layout and macro area signoff are follow-ups.
[Measured areas](bitcell/records/2026-12-29/area.json) · [Target spec](../spec/target-spec.md)

## Physical verification

Both layouts have zero violations with the curated sky130 deck and both
native cross-checks. The curated deck has the 154-rule content hash in the
target spec. The runner enables FEOL, BEOL, off-grid and floating-metal
checks in the PDK's `sky130A_mr.drc` (261 declared categories). For
`sky130A.lydrc` it changes only the hard-coded FEOL switch in a scratch
copy, enabling the front-end rules alongside the default BEOL and off-grid
checks (381 categories). Each native run must match its deck's independently
listed categories. The record lists the 326 declared native IDs that the
curated deck identifies as unmodeled, including `licon.7` for tap contact
enclosure and `n/psdm.5b` for implant enclosure of taps.
[Native rule list](bitcell/records/2026-12-29/native-only.txt) · [DRC reports](bitcell/records/2026-12-29/)

LVS matched all 6 devices, 7 nets and 5 pins in the single cell and all
96 devices, 46 nets and 14 pins in the array. The comparison checks MOS
flavour, W/L, named pin connections and body ties to the drawn supplies.
All 96 array bodies graded `verified`.
[Single-cell LVS](bitcell/records/2026-12-29/tapped_1x1.lvs.json.gz) · [Array LVS](bitcell/records/2026-12-29/tapped_4x4.lvs.json.gz)

Two edits to separate copies of the 4×4 layout test the checkers with the
same decks and reference.

| Planted layout edit | Observed rejection |
|---|---|
| Add a 0.10 µm-wide M1 branch to the substrate-tap landing | One width violation on each deck, `met1.width.1` curated and `m1.1` native |
| Omit the WL0 bridge between columns 1 and 2 (zero-based) | LVS rejects the WL0 anchor. It extracts 47 nets against 46 in the reference, with all 96 devices present |

[DRC control in the array report](bitcell/records/2026-12-29/tapped_4x4.curated.json.gz) · [Open word-line LVS](bitcell/records/2026-12-29/open_wl.lvs.json.gz)

## Reproduce

From the repository root, use the standalone KLayout 0.30.14 application
and the sky130A install pinned in `sim/toolchain.json`. The runner uses the
simulation harness's PDK discovery, including `PDK_ROOT` or `SKY130_PDK_PATH`.
`KLT_KLAYOUT_BINARY` can name the application if it is outside `PATH`.
[Layout pins](toolchain.json) · [PDK pin](../sim/toolchain.json)

```sh
uv venv .venv
. .venv/bin/activate
uv pip install "$(jq -r .klt_install layout/toolchain.json)" 'klayout==0.30.14'
python -m layout.bitcell.verify "$(mktemp -d)"
```

The runner regenerates both GDS files, compares their bytes with the
committed layouts, plants the faults and runs DRC, LVS and bounding-box
measurement. The printed output directory contains the inputs, KLayout
category lists and compressed klt JSON reports. The following command shows the retained array device counts and body verification.

```sh
gzip -dc layout/bitcell/records/2026-12-29/tapped_4x4.lvs.json.gz | jq '.counts, .body_verification'
```
