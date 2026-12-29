# sim

Testbenches and PVT corner results (ngspice). harness/ carries the generic sim-harness-core scaffold (see harness/README.md), extended in place with the sky130 corner registry and the `*_mm` mismatch Monte Carlo deck generator. `pdk.json` names the sky130A install and the block's PVT and Monte Carlo defaults, so a ratified bound is a config edit.

The [row decoder and word-line experiment](row-decoder/README.md) exercises the schematic decode path, its 128 loaded outputs and its far-end timing over the 45-point matrix.

The [sense-amplifier offset and decision bench](sense_amp/README.md) measures the read amplifier under local mismatch at two points.
