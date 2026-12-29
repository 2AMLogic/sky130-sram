# sim

Testbenches and PVT corner results (ngspice). harness/ carries the generic sim-harness-core scaffold (see harness/README.md), extended in place with the sky130 corner registry and the `tt_mm` mismatch Monte Carlo deck generator. `pdk.json` names the sky130A install and the block's PVT and Monte Carlo defaults, so a ratified bound is a config edit. [`input-register/`](input-register/README.md) characterizes the sampled-input register and clock buffer; its grid is run through `klt sim` on the batch fleet by its own runner, not `harness.cli`.
