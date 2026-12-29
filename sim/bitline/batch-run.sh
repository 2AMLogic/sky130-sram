#!/usr/bin/env bash
# Payload for a fleet repo-script job: the full 45-point bitline characterization.
# Needs ngspice and the sky130A install pinned in sim/toolchain.json.
set -euo pipefail
cd "$(dirname "$0")/.."
export SKY130_PDK_PATH="${SKY130_PDK_PATH:-$PDK_ROOT/$PDK_VARIANT}"
python3 -m harness.cli run bitline --jobs "$(nproc)" --num-threads 1
