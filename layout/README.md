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
periphery. The full array is measured [below](#128--64-array). Macro area
signoff is a follow-up.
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

## 128 × 64 array

The full bank is one mirrored 2 × 2 unit stepped 32 × 64 times. Successive
rows reflect about X and successive columns about Y, on the tile's pitch. The
unit owns everything periodic and draws it across its west and south seams,
so the stream holds three cells and 8,192 leaf placements.
[Array layout](bitcell/array_128x64.gds) · [Layout generator](bitcell/generate.py)

| Nets | Wiring in the array | Named access |
|---|---|---|
| `WL0`–`WL127` | Cell poly joined across each column pair on a contacted pad in its seam, strapped there to a 0.40 µm M3 row | West end of each M3 row, x = −0.885 µm |
| `BL0`–`BL63`, `BLB0`–`BLB63` | One continuous M1 track per port and column | M1 stub to y = −0.385 µm on the south edge |
| `VDD` | Two M2 straps per column | M3 bus along the north edge |
| `VSS` | Two M1 tracks per column and one M3 rail per row | West end of the row 0 rail |

A word line crosses the array only on M3, and no gate is more than one cell
pitch of poly from its strap. Word-line and bitline RC are not extracted or
simulated here. The tile's single substrate tap and M2 word-line pins are
replaced, so the tile and the array are separate layouts with separate
records.

Poly stops at each unit edge and the VDD bus is on M3 for a verification
reason as well. Poly, li, M1 and M2 together then never connect more than one
column pair. The native `sky130A.lydrc` rule `vpp.5` merges those four layers
into one region, and the pinned klt checks and extracts the array flat, so a
merge that spans the array dominates their run time.

### Taps and latch-up distance

Every cell keeps its contacted n+ well tap, so each of the 64 column wells
holds 128 taps wired to VDD. The south seam of each unit holds one contacted
p+ substrate tap beside each VSS track. That gives 8,192 substrate taps on a
4.10 µm row pitch, with centres alternately 3.68 and 1.70 µm apart along a
row. `klt tap-distance` bounds the Euclidean distance from every diffusion
point of the flattened array, edges and corners included, to the licon cut of
a tap wired to the named supply. The limit is the < 15 µm of LU.2 and LU.3 in
the pinned sky130A Magic rules. The three DRC decks do not check it.

| Rule | Subject | Taps counted | Worst distance (µm) |
|---|---|---|---:|
| LU.2 | N diffusion outside the wells | 8,192 p+ taps wired to VSS | 3.654 |
| LU.3 | P diffusion, well by well | 128 n+ taps wired to VDD in each of 64 wells | 2.045 |

[LU.2 report](bitcell/records/2027-01-01/array_128x64.lu2.json.gz) · [LU.3 report](bitcell/records/2027-01-01/array_128x64.lu3.json.gz) · [Tap connectivity](bitcell/tap_nets.json)

### Array verification

The array has zero violations on the curated deck and both native
cross-checks, with the tile's deck settings, category assertions and
narrow-M1 control. The 326 unmodeled native IDs are the same as the tile's.
[DRC reports](bitcell/records/2027-01-01/) · [Native rule list](bitcell/records/2027-01-01/native-only.txt)

**Before macro signoff**, resolve the separate
[Magic full-DRC finding](https://github.com/2AMLogic/sky130-sram/pull/80#issuecomment-8286443045).
Two poly contacts in every upstream leaf sit 215 nm from P diffusion.
The pinned sky130A Magic rule `licon.9 + psdm.5a` requires 235 nm.
This diagnostic is outside the three decks above.

LVS matched all 49,152 devices, 16,642 nets and 258 anchored pins against a
generated reference with one leaf per row and column. All 49,152 bodies
graded `verified`. A 0.14 µm M1 bridge from `BL32` to its neighbouring VSS
track in a copy of the layout is rejected with the same reference and
settings: 16,641 extracted nets and 257 pins against 16,642 and
258, with all devices present.
[Array LVS](bitcell/records/2027-01-01/array_128x64.lvs.json.gz) · [Planted short](bitcell/records/2027-01-01/short_bl.lvs.json.gz) · [Reference](bitcell/array_128x64.spice)

The cell is symmetric, so LVS also matches a column whose `BL` and `BLB`
names are swapped. A separate check reads the leaf's own port labels: each of
the 128 named column tracks carries its own port from all 128 rows.
[Port check](bitcell/records/2027-01-01/array_128x64.ports.json)

`klt erc` ran its findings rules with a stackup from li1 to met5 and the
sky130 deck's substrate isolation. VDD and VSS, labelled in every leaf, each
form one island. The supply-short checks ran for the metal stack and for the
path through the substrate, and found no short. All 64 wells are tied to VDD
and the substrate around them to VSS, through drawn licon cuts. The runner
requires 64 distinct well bodies and one substrate body in the report, each
tied only to its own supply under the staged specification. No check was
skipped or inapplicable and there are no findings. Antenna ratios are not
graded on the array.
[ERC report](bitcell/records/2027-01-01/array_128x64.erc.json.gz) · [Supply specification](bitcell/supply_erc.json)

### Array-only footprint

| Verified GDS | Bounding box (µm) | Area (µm²) | µm²/bit |
|---|---:|---:|---:|
| [128 × 64 array](bitcell/array_128x64.gds) | 345.005 × 263.055 | 90,755.290275 | 11.078527 |

These are array-only measurements over 8,192 bits. They include both tap
types, the word-line straps, supply rails and port landings, and no
periphery. The 21.97 µm²/bit ceiling applies to the finished macro.
[Verification record](bitcell/records/2027-01-01/record.json)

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

The 128 × 64 array has its own run in the same environment.

```sh
out="$(mktemp -d)"
python -m layout.bitcell.verify "$out" --array --jobs 2
jq '.sha256, .lvs, .planted_short_bl, .latchup' "$out/record.json"
(cd "$out" && jq -r '.sha256 | to_entries[] | "\(.value)  \(.key)"' record.json | sha256sum -c -)
```

The runner copies the pinned leaf GDS and SPICE include into `$out/upstream`,
regenerates the array GDS and reference in `$out`, checks them against the
checkout and copies both JSON specs. The port check, three DRC decks, both
LVS runs, supply ERC, tap-distance checks and area measurement all use these
staged files. Allow about 40 minutes with `--jobs 2`, mostly for LVS.

`record.json` contains the tool, PDK and deck identities, results and input
hashes captured before the checks. Those hashes describe the run directory
even if the checkout changes. The runner compares the hashes reported by
the tools with the captured values and rechecks the files before writing
the record. The last command verifies the six recorded inputs in place.
