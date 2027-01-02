# sim

Testbenches and PVT corner results (ngspice). harness/ carries the generic sim-harness-core scaffold (see harness/README.md), extended in place with the sky130 corner registry and the `*_mm` mismatch Monte Carlo deck generator. `pdk.json` names the sky130A install and the block's PVT and Monte Carlo defaults, so a ratified bound is a config edit.

The [hold SNM experiment](hold_snm/README.md) measures both butterfly lobes of the candidate 6T cell at nominal bias and regrades the retained DC curves.

The [row decoder and word-line experiment](row-decoder/README.md) exercises the schematic decode path, its 128 loaded outputs and its far-end timing over the 45-point matrix.

The [input register and clock buffer experiment](input-register/README.md) characterizes the sampled-input register and clock buffer; its grid is run through `klt sim` on the batch fleet by its own runner, not `harness.cli`.

The [bitline periphery bench](bitline/) characterizes one bit's write, precharge
and column isolation across the 45-point PVT matrix.

The [sense-amplifier offset and decision bench](sense_amp/README.md) measures the read amplifier under local mismatch at two points.

The [standby leakage bench](standby/README.md) solves one bit cell and each idle periphery block at DC and scales them to a partial array-plus-periphery total that does not yet include the control block or its delay line.

The [self-timed control bench](control/README.md) sequences one loaded column
and the row path over the 45-point matrix and estimates clock-to-data time.

The [full-macro smoke](macro/README.md) writes two words, partly overwrites one
under the byte mask and reads both back through the pins of the whole
transistor-level macro at nominal TT.
