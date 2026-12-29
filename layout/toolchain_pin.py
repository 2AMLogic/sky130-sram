"""Check the layout tools and sky130A revision before generating evidence."""

import hashlib
import json
import os
import subprocess
from pathlib import Path

import klayout

from sim.harness.pdk import find_pdk
from sim.harness.toolchain import load_pins


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check():
    pins = json.loads(Path(__file__).with_name("toolchain.json").read_text())
    install = pins["klt_install"]
    try:
        version = json.loads(subprocess.check_output(["klt", "version", "--format", "json"]))
    except (OSError, subprocess.CalledProcessError, ValueError) as err:
        raise RuntimeError(f"Cannot identify klt. Install with: uv pip install '{install}'") from err
    if version.get("git_commit") != pins["klt_last_verified_commit"] or version.get("dirty") is not False:
        raise RuntimeError(f"Need the clean layout klt pin, found {version.get('version')}. "
                           f"Install with: uv pip install '{install}'")
    commands = {entry["name"] for entry in version.get("commands", [])}
    missing = set(pins["klt_required_commands"]) - commands
    if missing:
        raise RuntimeError(f"klt is missing {sorted(missing)}. Install with: uv pip install '{install}'")

    expected = version["klayout_version_expected"]
    binary = os.environ.get("KLT_KLAYOUT_BINARY", "klayout")
    try:
        banner = subprocess.check_output([binary, "-v"], text=True).strip()
    except (OSError, subprocess.CalledProcessError) as err:
        raise RuntimeError(f"Cannot run KLayout {expected} at {binary}. Set KLT_KLAYOUT_BINARY.") from err
    if banner != f"KLayout {expected}" or {klayout.__version__, version["klayout_version"]} != {expected}:
        raise RuntimeError(f"Need KLayout {expected} for the application, klt and generator. "
                           f"Found {banner}, {version['klayout_version']} and {klayout.__version__}.")

    pdk = find_pdk()
    if pdk.variant != "sky130A" or pdk.version != load_pins()["pdk_version"]:
        raise RuntimeError(f"Unexpected PDK {pdk.variant} {pdk.version}. See sim/toolchain.json.")
    for name, digest in pins["native_deck_sha256"].items():
        path = pdk.path / "libs.tech/klayout/drc" / name
        if sha256(path) != digest:
            raise ValueError(f"Native deck differs from layout/toolchain.json: {path}")
    return pdk, pins
