"""Mismatch Monte Carlo decks: one seeded ngspice deck per sample.

GENERIC CORE: :func:`make_plan` reads a block's Monte Carlo defaults from the
``monte_carlo`` block of its ``sim/pdk.json`` -- the model-library section
that switches local mismatch on, the temperature it runs at, the minimum
sample count an evidence run needs and the base seed -- together with the
block's supply (:func:`corners.pvt_axes`), and returns a
:class:`MonteCarloPlan`: N samples of one PVT point, each with a seed of its
own. :func:`compose_decks` / :func:`write_decks` render the sample decks
through :func:`runner.compose_deck` (``.options seed=<n>`` per sample) and
:func:`run_sample` simulates one of them. Every threshold comes from the
config -- the sample floor, the supply and the temperature are never
literals here -- so a ratified bound is a config edit, not a code edit.

EXTENSION POINT -- the mismatch mechanism is whatever the library section
does, and this module does not model it. sky130's ``tt_mm`` sets
``mc_mm_switch=1``, which lets every MOS instance draw its own ``AGAUSS``
offset (measured on sky130A with ngspice-47, 2026-12-15: three identical
instances in one deck read three different currents, and the ``tt`` section
reads them identical). What this module owns is the part that generalizes:

- One deck is one sample, i.e. one ngspice invocation, exactly as one
  :class:`corners.PvtPoint` is one invocation for a PVT grid; the samples
  differ only in their seed.
- The seed is in the deck (``.options seed=<n>``), so a retained deck replays
  its sample without any state outside the file. The same seed reproduces a
  draw bit for bit, a different seed gives a different one, and no seed at
  all gives a new draw on every run.
- A seed is derived, never random (:func:`derive_seed`): the same plan always
  composes the same decks.

Running a plan's samples is a grid, and a grid does not run here: it
belongs to the repo's batch simulation path. :func:`run_sample` simulates
one sample, for a debug probe or a smoke test.
"""

from __future__ import annotations

import hashlib
import math
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from .corners import (
    CORNER_SETS,
    SKY130_MISMATCH_CORNER_SET,
    SKY130_SKEWED_MISMATCH_CORNERS,
    Corner,
    CornerSelectionError,
    PvtPoint,
    pvt_axes,
    resolve_corners,
)
from .pdk import Pdk
from .runner import DEFAULT_TIMEOUT_S, PointResult, compose_deck, run_point
from .testbench import Testbench

#: The ``sim/pdk.json`` block :func:`mc_config` reads.
CONFIG_KEY = "monte_carlo"
CONFIG_KEYS = ("corner", "temperature_c", "min_samples", "base_seed")

#: Derived seeds are spread over ``1 <= seed <= SEED_MODULUS``, well inside
#: ngspice's 32-bit seed range (``runner.SEED_MAX_EXCLUSIVE``).
SEED_MODULUS = 2_000_000_000


class McConfigError(ValueError):
    """The ``monte_carlo`` block of a block's ``sim/pdk.json`` is unusable."""


class SampleCountError(ValueError):
    """A plan with fewer samples than the configured floor, not declared a
    pilot."""


@dataclass(frozen=True)
class MonteCarloConfig:
    """The ``monte_carlo`` block of a block's ``sim/pdk.json``, validated."""

    corner: str
    temperature_c: float
    min_samples: int
    base_seed: int


def _finite_number(value, where: str, source: str) -> float:
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
    ):
        raise McConfigError(
            f"{source}: {CONFIG_KEY}.{where} must be a finite number, "
            f"got {type(value).__name__} {value!r}"
        )
    return float(value)


def _integer(value, where: str, source: str, minimum: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise McConfigError(
            f"{source}: {CONFIG_KEY}.{where} must be an integer >= {minimum}, "
            f"got {type(value).__name__} {value!r}"
        )
    return value


def mc_config(
    config: Mapping[str, object], source: str = "sim/pdk.json"
) -> MonteCarloConfig:
    """Validate the ``monte_carlo`` block of a block's ``sim/pdk.json``.

    Every key in :data:`CONFIG_KEYS` is required; ``_``-prefixed keys are
    commentary and any other key is a typo (:class:`McConfigError` naming
    ``source``), so a misspelt threshold cannot silently fall back.
    """
    if CONFIG_KEY not in config:
        raise McConfigError(f"{source}: missing required key {CONFIG_KEY!r}")
    block = config[CONFIG_KEY]
    if not isinstance(block, Mapping):
        raise McConfigError(
            f"{source}: {CONFIG_KEY!r} must be a JSON object, got {type(block).__name__}"
        )
    unknown = sorted(
        str(k) for k in block if not str(k).startswith("_") and k not in CONFIG_KEYS
    )
    if unknown:
        raise McConfigError(
            f"{source}: unknown {CONFIG_KEY} key(s) {', '.join(unknown)}; "
            f"known: {', '.join(CONFIG_KEYS)} (prefix a comment key with '_')"
        )
    for key in CONFIG_KEYS:
        if key not in block:
            raise McConfigError(
                f"{source}: {CONFIG_KEY} is missing required key {key!r}"
            )
    corner = block["corner"]
    if not isinstance(corner, str) or not corner.strip():
        raise McConfigError(
            f"{source}: {CONFIG_KEY}.corner must be a non-blank string, got {corner!r}"
        )
    return MonteCarloConfig(
        corner=corner.strip(),
        temperature_c=_finite_number(block["temperature_c"], "temperature_c", source),
        min_samples=_integer(block["min_samples"], "min_samples", source, 1),
        base_seed=_integer(block["base_seed"], "base_seed", source, 0),
    )


def derive_seed(base_seed: int, sample_key: str, sample_index: int) -> int:
    """A reproducible per-sample seed: SHA-256 over
    ``(base_seed, sample_key, sample_index)``, folded into
    ``1 <= seed <= SEED_MODULUS``.

    The derivation ``gf180-sram`` uses for its own campaigns: a function of
    its inputs only, never Python's ``hash()``, which is salted per process.
    """
    digest = hashlib.sha256(
        f"{base_seed}:{sample_key}:{sample_index}".encode()
    ).hexdigest()
    return int(digest[:8], 16) % SEED_MODULUS + 1


@dataclass(frozen=True)
class MonteCarloPlan:
    """N seeded samples of one PVT point under one mismatch corner.

    ``n`` below ``min_samples`` is a :class:`SampleCountError` unless
    ``pilot`` says the run is a non-evidence pilot (a smoke run, a debug
    probe); a recorded sample set is expected to meet the configured floor.
    """

    corner: Corner
    temp_c: float
    vdd: float
    n: int
    base_seed: int
    min_samples: int
    pilot: bool = False

    def __post_init__(self) -> None:
        for name, minimum in (("n", 1), ("min_samples", 1), ("base_seed", 0)):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
                raise ValueError(
                    f"{name} must be an integer >= {minimum}, got {value!r}"
                )
        if self.n < self.min_samples and not self.pilot:
            raise SampleCountError(
                f"{self.n} samples is below the configured floor of {self.min_samples}; "
                "pass pilot=True for a run that is not evidence"
            )
        if len(set(self.seeds())) != self.n:
            raise ValueError(
                f"base_seed {self.base_seed} derives the same seed for two samples of "
                f"{self.point.corner_id}; choose another base_seed"
            )

    @property
    def point(self) -> PvtPoint:
        """The PVT point every sample of this plan simulates."""
        return PvtPoint(corner=self.corner, temp_c=self.temp_c, vdd=self.vdd)

    def seed(self, index: int) -> int:
        """The seed of sample ``index`` (``0 <= index < n``)."""
        if not 0 <= index < self.n:
            raise IndexError(f"sample index {index} is outside 0..{self.n - 1}")
        return derive_seed(self.base_seed, self.point.corner_id, index)

    def seeds(self) -> list[int]:
        """Every sample's seed, in sample order."""
        return [
            derive_seed(self.base_seed, self.point.corner_id, index)
            for index in range(self.n)
        ]

    def sample_id(self, index: int) -> str:
        """``<corner-id>_mc<index>`` -- the sample's deck and log name."""
        return f"{self.point.corner_id}_mc{index:04d}"


def make_plan(
    config: Mapping[str, object],
    n: int | None = None,
    base_seed: int | None = None,
    pilot: bool = False,
    corner: str | None = None,
    temp_c: float | None = None,
    vdd: float | None = None,
) -> MonteCarloPlan:
    """A plan for ``n`` samples (default: the configured floor) under the
    ``sim/pdk.json`` ``monte_carlo`` block, at its temperature and the
    configured nominal supply. ``base_seed`` overrides the configured one.

    ``corner`` (a mismatch-enabled ``*_mm`` corner name), ``temp_c`` and
    ``vdd`` select another statistical point; each defaults to the config."""
    source = "sim/pdk.json"
    mc = mc_config(config, source)
    axes = pvt_axes(config, source)
    name = mc.corner if corner is None else corner
    try:
        selected = resolve_corners([name])
    except CornerSelectionError as exc:
        raise McConfigError(
            f"{source}: {CONFIG_KEY}.corner {name!r} is not a registered corner ({exc})"
        ) from exc
    allowed = set(CORNER_SETS[SKY130_MISMATCH_CORNER_SET])
    if corner is not None:
        allowed |= {c.name for c in SKY130_SKEWED_MISMATCH_CORNERS}
    if len(selected) != 1 or selected[0].name not in allowed:
        raise McConfigError(
            f"{source}: {CONFIG_KEY}.corner {name!r} must resolve to exactly one "
            f"mismatch-enabled corner from {SKY130_MISMATCH_CORNER_SET!r}"
        )
    return MonteCarloPlan(
        corner=selected[0],
        temp_c=mc.temperature_c if temp_c is None else float(temp_c),
        vdd=axes.nominal_supply_v if vdd is None else float(vdd),
        n=mc.min_samples if n is None else n,
        base_seed=mc.base_seed if base_seed is None else base_seed,
        min_samples=mc.min_samples,
        pilot=pilot,
    )


def compose_decks(tb: Testbench, pdk: Pdk, plan: MonteCarloPlan) -> list[str]:
    """The plan's N sample decks, in sample order."""
    return [compose_deck(tb, pdk, plan.point, seed=seed) for seed in plan.seeds()]


def write_decks(
    tb: Testbench, pdk: Pdk, plan: MonteCarloPlan, directory: Path | str
) -> list[Path]:
    """Write the sample decks to ``directory`` as ``<sample-id>.spice``."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    paths = []
    for index, deck in enumerate(compose_decks(tb, pdk, plan)):
        path = directory / f"{plan.sample_id(index)}.spice"
        path.write_text(deck)
        paths.append(path)
    return paths


def run_sample(
    tb: Testbench,
    pdk: Pdk,
    plan: MonteCarloPlan,
    index: int,
    workdir: Path,
    timeout_s: int = DEFAULT_TIMEOUT_S,
    log_dir: Path | None = None,
) -> PointResult:
    """Simulate sample ``index`` of ``plan`` (one ngspice invocation)."""
    return run_point(
        tb,
        pdk,
        plan.point,
        workdir,
        timeout_s=timeout_s,
        log_dir=log_dir,
        seed=plan.seed(index),
        artifact_id=plan.sample_id(index),
    )
