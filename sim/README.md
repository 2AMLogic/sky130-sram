# sim

Testbenches and PVT corner results (ngspice). harness/ carries the generic sim-harness-core scaffold (see harness/README.md), extended in place with the sky130 corner registry and the `*_mm` mismatch Monte Carlo deck generator. `pdk.json` names the sky130A install and the block's PVT and Monte Carlo defaults, so a ratified bound is a config edit. Each experiment has its own directory: [`sense_amp/`](sense_amp/README.md) (offset and decision bench with its records).
