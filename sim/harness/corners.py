"""Process / voltage / temperature corner definitions and PVT grid mechanics.

GENERIC CORE:

- The classic five-corner MOS process sweep (``tt``, ``ff``, ``ss``, ``fs``,
  ``sf``) most open PDKs ship a ``.lib`` section for, registered below as the
  default ``CORNER_SETS["mos"]``. ``CORNER_SETS["tt"]`` is the reduced,
  single-corner smoke-test set (not a valid evidence matrix on its own).
- :class:`Corner`, :class:`PvtPoint`, :func:`build_grid`, :func:`supply_points`,
  :func:`resolve_corners` -- the PVT-grid arithmetic itself (a corner ×
  temperature × supply full factorial, in a stable order).
- :func:`select_corner_names` -- which selection a run uses: an explicit
  ``--corners`` override, else the testbench manifest's ``corners``, else
  :data:`DEFAULT_CORNER_SET`. Empty or unknown selections are a
  :class:`CornerSelectionError`, never a silent fallback.
- :func:`sabotage` -- the harness's negative control: forces every corner's
  sections to typical so a corner-runner self-test can prove that switching
  corners actually changes what gets simulated, rather than silently
  simulating typical everywhere no matter what was asked for.
- :func:`library_sections` / :func:`check_sections` -- which ``.lib``
  sections a model library defines, and the refusal of a corner that
  selects one it does not (:class:`UnknownSectionError`). ``runner.compose_deck``
  runs the check, so a wrong section name fails before any simulator runs.
- :func:`pvt_axes` -- the block's supply and temperature axes as its
  ``sim/pdk.json`` states them (a :class:`PvtConfigError` when it does not),
  so a ratified bound is a config edit, never a code edit.

EXTENSION POINT -- corner sections don't generalize across PDKs (a PDK's
``.lib`` section names for "fast", "slow", or a device family other than MOS
are PDK-specific), and *which* additional corners matter is block-specific
(a SAR ADC cares about CDAC capacitor corners; a bandgap cares about
resistor and BJT corners; plenty of blocks need only the five MOS corners
as-is). Two ways to extend:

1. Edit the ``sections`` tuple on the built-in :data:`CORNERS` entries if
   this PDK's model library uses different section names than the
   ``tt``/``ff``/``ss``/``fs``/``sf`` default (most open PDKs use exactly
   these names; if not, this is the one edit new to this PDK).
2. Call :func:`register_corner` (and optionally :func:`register_corner_set`)
   to add block-specific corners on top -- see
   ``gf180-sar-adc/sim/harness/corners.py`` for a worked example that adds
   MiM/MOS-cap-dominated corners for a CDAC-heavy block.

This block's own registrations (sky130) are at the bottom of the module.
"""

from __future__ import annotations

import itertools
import math
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

# Default PVT axes. A block's own CLAUDE.md / spec should state its PVT
# requirement explicitly; these are reasonable open-PDK defaults to start
# from, not a substitute for that statement.
DEFAULT_TEMPERATURES_C: tuple[float, ...] = (-40.0, 25.0, 125.0)
DEFAULT_NOMINAL_SUPPLY_V: float = 1.8
SupplyTolerance = float | tuple[float, float]
DEFAULT_SUPPLY_TOLERANCE: SupplyTolerance = (0.10, 0.15 / DEFAULT_NOMINAL_SUPPLY_V)

#: Device families in the order their ``.lib`` sections are included in the
#: generated deck (see runner.compose_deck). The generic core sweeps only
#: "mos" by default; a block adds families (and per-corner sections for them)
#: as it needs them.
FAMILIES: tuple[str, ...] = ("mos",)


@dataclass(frozen=True)
class Corner:
    """A named process corner: an ordered list of model ``.lib`` sections,
    one per entry in :data:`FAMILIES`."""

    name: str
    sections: tuple[str, ...]
    description: str = ""


#: The classic five MOS corners. Section names match FAMILIES = ("mos",);
#: most open PDKs use exactly these strings as their `.lib` section names --
#: if this PDK's model library uses different ones, edit the tuples below
#: rather than the surrounding mechanics.
CORNERS: dict[str, Corner] = {
    "tt": Corner("tt", ("tt",), "typical NMOS / typical PMOS"),
    "ff": Corner("ff", ("ff",), "fast NMOS / fast PMOS"),
    "ss": Corner("ss", ("ss",), "slow NMOS / slow PMOS"),
    "fs": Corner("fs", ("fs",), "fast NMOS / slow PMOS"),
    "sf": Corner("sf", ("sf",), "slow NMOS / fast PMOS"),
}

CORNER_SETS: dict[str, tuple[str, ...]] = {
    # Minimum bar for a quick smoke run. Not a valid evidence matrix on its own.
    "tt": ("tt",),
    # The five classic MOS corners -- the default.
    "mos": ("tt", "ff", "ss", "fs", "sf"),
}
DEFAULT_CORNER_SET = "mos"


def register_corner(
    name: str, sections: tuple[str, ...], description: str = "", *, sets: tuple[str, ...] = ()
) -> None:
    """Extension point: add a block-specific corner (and optionally the
    corner set(s) it belongs to) on top of the generic core.

    ``sections`` must have one entry per :data:`FAMILIES` in order -- add to
    ``FAMILIES`` first if this corner needs a device family the core does not
    already sweep (e.g. a capacitor or resistor family).
    """
    if len(sections) != len(FAMILIES):
        raise ValueError(
            f"corner {name!r}: {len(sections)} section(s) given, "
            f"expected one per family {FAMILIES!r}"
        )
    CORNERS[name] = Corner(name=name, sections=sections, description=description)
    for set_name in sets:
        CORNER_SETS[set_name] = CORNER_SETS.get(set_name, ()) + (name,)


def register_corner_set(name: str, corner_names: tuple[str, ...]) -> None:
    """Extension point: name a group of (already-registered) corners."""
    unknown = [c for c in corner_names if c not in CORNERS]
    if unknown:
        raise KeyError(f"corner set {name!r} references unknown corner(s): {unknown}")
    CORNER_SETS[name] = tuple(corner_names)


class CornerSelectionError(KeyError, ValueError):
    """A corner selection that cannot be resolved: empty, blank, or naming a
    corner / corner set that is not registered.

    Subclasses ``KeyError`` (what :func:`resolve_corners` raised for unknown
    names before) and ``ValueError`` (what manifest validation raises), so
    existing ``except`` clauses keep working. ``str()`` is the plain message,
    not ``KeyError``'s quoted repr, so a CLI can print it as-is.
    """

    def __str__(self) -> str:
        return str(self.args[0]) if self.args else ""


class UnknownSectionError(CornerSelectionError):
    """A corner selects a ``.lib`` section the PDK's model library does not
    define (see :func:`check_sections`)."""


def parse_corner_list(text: str) -> list[str]:
    """Split a comma-separated ``--corners`` value into names.

    Surrounding whitespace is ignored; an empty value or an empty element
    (``""``, ``"mos,"``, ``" , "``) is a :class:`CornerSelectionError` rather
    than silently meaning "the default".
    """
    names = [part.strip() for part in text.split(",")]
    if not any(names):
        raise CornerSelectionError("empty corner selection; name at least one corner or corner set")
    if not all(names):
        raise CornerSelectionError(f"corner selection {text!r} contains an empty name")
    return names


def select_corner_names(
    cli_names: list[str] | tuple[str, ...] | None,
    manifest_names: list[str] | tuple[str, ...] | None,
) -> list[str]:
    """Which corner / corner-set names a run should use.

    Precedence: an explicit CLI selection (``cli_names`` not ``None``) wins;
    otherwise the testbench manifest's ``corners`` selection; otherwise the
    generic :data:`DEFAULT_CORNER_SET`. A selection that is present but
    empty is an error, never a fallback to the next source.
    """
    for source, names in (("--corners", cli_names), ("manifest 'corners'", manifest_names)):
        if names is None:
            continue
        names = list(names)
        if not names:
            raise CornerSelectionError(f"{source}: empty corner selection")
        return names
    return [DEFAULT_CORNER_SET]


def resolve_corners(names: list[str] | tuple[str, ...] | None) -> list[Corner]:
    """Turn a list of corner *or* corner-set names into Corner objects.

    ``None`` means the generic :data:`DEFAULT_CORNER_SET`. An empty list, a
    blank name, or a name that is neither a registered corner nor a
    registered corner set raises :class:`CornerSelectionError`.
    """
    if names is None:
        names = [DEFAULT_CORNER_SET]
    names = list(names)
    if not names:
        raise CornerSelectionError("empty corner selection; name at least one corner or corner set")
    resolved: list[Corner] = []
    seen: set[str] = set()
    for name in names:
        if not isinstance(name, str) or not name.strip():
            raise CornerSelectionError(f"invalid corner name {name!r}")
        expanded = CORNER_SETS.get(name, (name,))
        for corner_name in expanded:
            if corner_name in seen:
                continue
            if corner_name not in CORNERS:
                raise CornerSelectionError(
                    f"unknown corner {corner_name!r}; "
                    f"known corners: {', '.join(sorted(CORNERS))}; "
                    f"known sets: {', '.join(sorted(CORNER_SETS))}"
                )
            seen.add(corner_name)
            resolved.append(CORNERS[corner_name])
    return resolved


# `.lib name` opens a section definition; `.lib "file" name` includes one.
_LIB_RE = re.compile(r"^\.(?:lib|library)\s+(\S+)(?:\s+(\S+))?", re.IGNORECASE)
_ENDL_RE = re.compile(r"^\.endl\b", re.IGNORECASE)


def library_sections(model_lib: Path | str) -> frozenset[str]:
    """The ``.lib`` sections ``model_lib`` defines at its top level.

    These are the names a deck can select with ``.lib "<model_lib>" <section>``.
    A section defined inside another one is reachable only through that outer
    section, so it is not listed; a ``.lib "file" section`` line is an include,
    not a definition. Directive case is ignored the way ngspice ignores it.
    """
    sections: set[str] = set()
    depth = 0
    with open(model_lib, encoding="utf-8", errors="replace") as handle:
        for raw in handle:
            line = raw.split("$", 1)[0].split(";", 1)[0].strip()
            if not line.startswith("."):
                continue
            if _ENDL_RE.match(line):
                depth = max(depth - 1, 0)
                continue
            match = _LIB_RE.match(line)
            if match is None or match.group(2) is not None:
                continue
            if depth == 0:
                sections.add(match.group(1))
            depth += 1
    return frozenset(sections)


def check_sections(corner: Corner, model_lib: Path | str) -> None:
    """Raise :class:`UnknownSectionError` unless ``model_lib`` defines every
    section ``corner`` selects.

    The section names a corner carries are only meaningful against the model
    library the resolved PDK ships; a typo or a stale name is otherwise left
    to the simulator to report, after the deck has been written and launched.
    """
    available = library_sections(model_lib)
    unknown = [section for section in corner.sections if section not in available]
    if unknown:
        raise UnknownSectionError(
            f"corner {corner.name!r} selects section(s) {', '.join(map(repr, unknown))} "
            f"that {model_lib} does not define; defined sections: "
            f"{', '.join(sorted(available)) or '(none)'}"
        )


def sabotage(corner_list: list[Corner]) -> list[Corner]:
    """Return the same corner *names* with every section forced to typical.

    This is the harness's negative control, not a feature: it reproduces the
    exact silent failure mode a corner sweep is most exposed to -- a runner
    that appears to sweep process corners but actually simulates typical
    everywhere (wrong model include, ignored parameter, wrong section name).
    A self-test should run once normally and once sabotaged; the sabotaged
    run's per-axis sensitivity checks (see report.axis_sensitivity) MUST
    fail. If they pass, corner switching is not taking effect and every
    downstream evidence record is worthless. Force ``--no-write`` whenever
    this is used -- a sabotaged run must never enter the evidence tree.
    """
    typical = CORNERS["tt"].sections
    return [
        Corner(name=corner.name, sections=typical, description=f"SABOTAGED ({corner.description})")
        for corner in corner_list
    ]


def supply_points(
    nominal_v: float = DEFAULT_NOMINAL_SUPPLY_V,
    tolerance: SupplyTolerance = DEFAULT_SUPPLY_TOLERANCE,
) -> list[float]:
    """Nominal and any nonzero tolerance rails, low to high."""
    low, high = tolerance if isinstance(tolerance, tuple) else (tolerance, tolerance)
    points = [round(nominal_v, 6)]
    if low > 0:
        points.insert(0, round(nominal_v * (1.0 - low), 6))
    if high > 0:
        points.append(round(nominal_v * (1.0 + high), 6))
    return points


class PvtConfigError(ValueError):
    """The block's ``sim/pdk.json`` does not state a usable PVT axis."""


@dataclass(frozen=True)
class PvtAxes:
    """The block's supply and temperature axes, as its config states them."""

    nominal_supply_v: float
    supply_tolerance: SupplyTolerance
    temperatures_c: tuple[float, ...]
    #: Process sections the block's matrix must include, by corner name. Empty
    #: means the config pins none and only a minimum count is checked.
    process_corners: tuple[str, ...] = ()


def _axis_number(value, where: str, source: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise PvtConfigError(
            f"{source}: {where} must be a finite number, got {type(value).__name__} {value!r}"
        )
    return float(value)


def parse_supply_tolerance(value: object, source: str) -> SupplyTolerance:
    """Parse a symmetric fraction or a pair of lower and upper fractions."""

    def fraction(number: object, field: str) -> float:
        tolerance = _axis_number(number, field, source)
        if not 0 <= tolerance < 1:
            raise PvtConfigError(
                f"{source}: {field} must satisfy 0 <= tolerance < 1, got {tolerance!r}"
            )
        return tolerance

    field = "'supply_tolerance'"
    if isinstance(value, (list, tuple)):
        if len(value) != 2:
            raise PvtConfigError(f"{source}: {field} needs two entries: lower and upper fractions")
        return fraction(value[0], f"{field}[0]"), fraction(value[1], f"{field}[1]")
    return fraction(value, field)


def pvt_axes(config: Mapping[str, object], source: str = "sim/pdk.json") -> PvtAxes:
    """The PVT axes a block's ``sim/pdk.json`` states: ``nominal_supply_v`` (> 0),
    ``supply_tolerance`` (one fraction or a [lower, upper] pair) and ``temperatures_c``
    (a non-empty array of numbers). An optional ``process_corners`` array names
    the process sections the matrix must include.

    Every key is required: a block's supply and temperature bounds are its
    specification, so they are read from the config rather than defaulted to
    the generic :data:`DEFAULT_*` constants. A missing or malformed key is a
    :class:`PvtConfigError` naming it and ``source``.
    """
    axes: dict[str, object] = {}
    for key in ("nominal_supply_v", "supply_tolerance", "temperatures_c"):
        if key not in config:
            raise PvtConfigError(f"{source}: missing required key {key!r} for the PVT axes")
        axes[key] = config[key]

    nominal = _axis_number(axes["nominal_supply_v"], "'nominal_supply_v'", source)
    if nominal <= 0:
        raise PvtConfigError(f"{source}: 'nominal_supply_v' must be > 0, got {nominal!r}")
    tolerance = parse_supply_tolerance(axes["supply_tolerance"], source)
    temperatures = axes["temperatures_c"]
    if not isinstance(temperatures, (list, tuple)):
        raise PvtConfigError(
            f"{source}: 'temperatures_c' must be a JSON array of numbers, "
            f"got {type(temperatures).__name__}"
        )
    if not temperatures:
        raise PvtConfigError(f"{source}: 'temperatures_c' is empty; give at least one temperature")
    processes = config.get("process_corners", [])
    if not isinstance(processes, (list, tuple)) or not all(
        isinstance(c, str) and c for c in processes
    ):
        raise PvtConfigError(
            f"{source}: 'process_corners' must be a JSON array of corner names"
        )
    if len(set(processes)) != len(processes):
        raise PvtConfigError(f"{source}: 'process_corners' repeats a corner name")
    return PvtAxes(
        process_corners=tuple(processes),
        nominal_supply_v=nominal,
        supply_tolerance=tolerance,
        temperatures_c=tuple(
            _axis_number(t, f"'temperatures_c'[{i}]", source)
            for i, t in enumerate(temperatures)
        ),
    )


def _format_supply(vdd: float) -> str:
    """Shortest fixed-point text of ``vdd`` with >= 2 and <= 6 decimals."""
    text = f"{vdd:.6f}".rstrip("0")
    whole, _, frac = text.partition(".")
    return f"{whole}.{frac.ljust(2, '0')}"


class DuplicateArtifactError(ValueError):
    """Two grid points map to the same per-point artifact id."""


def check_unique_artifact_ids(points: "list[PvtPoint]") -> None:
    """Raise :class:`DuplicateArtifactError` if any two points share a
    ``corner_id`` (and so would overwrite each other's deck and log)."""
    seen: dict[str, PvtPoint] = {}
    dupes: list[str] = []
    for point in points:
        cid = point.corner_id
        if cid in seen:
            dupes.append(cid)
        seen[cid] = point
    if dupes:
        raise DuplicateArtifactError(
            "duplicate PVT artifact id(s) in grid: "
            + ", ".join(sorted(set(dupes)))
            + "; remove duplicate corners/temperatures/supplies"
        )


@dataclass(frozen=True)
class PvtPoint:
    """One point in the PVT grid -- exactly one ngspice invocation."""

    corner: Corner
    temp_c: float
    vdd: float
    index: int = field(default=0, compare=False)

    @property
    def corner_id(self) -> str:
        """``<process>_<temp>c_<supply>v`` -- the per-corner log/evidence id.

        The supply keeps at least two decimals (``1.80``) and grows to as many
        as needed (up to 6, matching :func:`supply_points` rounding) so close
        supplies such as 1.801 and 1.804 get distinct ids. Grids whose
        supplies are exact to two decimals (the defaults) keep their
        historical ids.
        """
        return f"{self.corner.name}_{self.temp_c:g}c_{_format_supply(self.vdd)}v"

    def as_dict(self) -> dict:
        return {
            "corner": self.corner.name,
            "corner_sections": list(self.corner.sections),
            "temp_c": self.temp_c,
            "vdd": self.vdd,
            "corner_id": self.corner_id,
        }


def build_grid(
    corners: list[Corner],
    temperatures: list[float] | tuple[float, ...],
    supplies: list[float],
) -> list[PvtPoint]:
    """Full factorial P x V x T grid, in a stable, reproducible order."""
    return [
        PvtPoint(corner=corner, temp_c=float(temp), vdd=float(vdd), index=i)
        for i, (corner, temp, vdd) in enumerate(
            itertools.product(corners, temperatures, supplies)
        )
    ]


def configured_grid(config: Mapping[str, object], source: str = "sim/pdk.json") -> list[PvtPoint]:
    """The full PVT grid a block config states (:func:`pvt_axes`), in its order."""
    axes = pvt_axes(config, source)
    return build_grid(
        resolve_corners(axes.process_corners),
        axes.temperatures_c,
        supply_points(axes.nominal_supply_v, axes.supply_tolerance),
    )


# ---------------------------------------------------------------------------
# This block's corners: sky130_fd_pr on sky130A.
# ---------------------------------------------------------------------------

#: The five MOS process sections of ``libs.tech/ngspice/sky130.lib.spice``.
#: sky130 names its mixed corners PMOS first, the opposite of the generic
#: descriptions above: the NFET / PFET drive currents measured on sky130A
#: (open_pdks c6d73a3; Vgs = Vds = 1.8 V, W/L = 1.0/0.15 um, 27 C) are
#: sf = 0.584 / 0.251 mA and fs = 0.419 / 0.311 mA against tt = 0.501 / 0.297
#: mA, i.e. a fast NFET with a slow PFET in ``sf``.
SKY130_CORNERS: tuple[Corner, ...] = (
    Corner("tt", ("tt",), "typical NMOS / typical PMOS"),
    Corner("ff", ("ff",), "fast NMOS / fast PMOS"),
    Corner("ss", ("ss",), "slow NMOS / slow PMOS"),
    Corner("fs", ("fs",), "slow NMOS / fast PMOS (library label 'Fast-Slow')"),
    Corner("sf", ("sf",), "fast NMOS / slow PMOS (library label 'Slow-Fast')"),
)

#: The library's typical section with per-instance mismatch switched on
#: (``mc_mm_switch=1``): every MOS instance draws its own AGAUSS offset.
SKY130_MISMATCH_CORNER = Corner(
    "tt_mm", ("tt_mm",), "typical MOS with per-instance mismatch (mc_mm_switch=1)"
)

#: The other process sections with mismatch on, for statistical points away
#: from nominal. Registered by name only: ``sky130_mm`` stays the nominal
#: ``tt_mm`` point that ``montecarlo.make_plan`` defaults to.
SKY130_SKEWED_MISMATCH_CORNERS: tuple[Corner, ...] = tuple(
    Corner(f"{c.name}_mm", (f"{c.name}_mm",), f"{c.description}, per-instance mismatch")
    for c in SKY130_CORNERS
    if c.name != "tt"
)

SKY130_CORNER_SET = "sky130"
SKY130_MISMATCH_CORNER_SET = "sky130_mm"


def register_sky130() -> None:
    """Register this block's sky130 corners and corner sets (idempotent).

    Re-registers the five MOS sections with their sky130 descriptions, adds
    the ``tt_mm`` mismatch corner, and names the sets ``sky130`` (the five
    process corners) and ``sky130_mm`` (``tt_mm`` alone) for a manifest's
    ``corners`` selection.
    """
    for corner in (*SKY130_CORNERS, SKY130_MISMATCH_CORNER, *SKY130_SKEWED_MISMATCH_CORNERS):
        register_corner(corner.name, corner.sections, corner.description)
    register_corner_set(SKY130_CORNER_SET, tuple(c.name for c in SKY130_CORNERS))
    register_corner_set(SKY130_MISMATCH_CORNER_SET, (SKY130_MISMATCH_CORNER.name,))


register_sky130()
