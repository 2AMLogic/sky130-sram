"""SRAM waveform graders: a measured value in stated units, and a verdict.

BLOCK EXTENSION of sim-harness-core (sky130-sram), patterned on the sibling
canaries' reducers -- gf180-sram's ``sim/lib/snm_extract.py`` and
``sim/macro-timing/timing.py``, sg13g2-sram's ``sim/array/write_signoff.py``
-- and kept to in-memory extraction and grading: no file reading, no deck
generation (``montecarlo.py`` and ``runner.py`` own that) and no reporting
(``report.py`` owns that). Every grader takes numerical samples -- a trace
of ``(time, voltage)`` pairs, a pair of voltage-transfer curves, or the
observations of one stimulus sweep -- with the measurement's settings and
bounds, and returns a :class:`Grade`: the measured value (volts or seconds),
the bound it was graded against, a pass/fail verdict and the detail behind
it. Nothing here knows the sky130 process, a simulator or a spec number: the
bounds are the caller's, so a ratified limit (issue #1) is a config edit,
and ``sim/test_sram_graders.py`` runs without a PDK.

Verdicts
--------

* A measurement that succeeds is graded against its bound (``min_v``,
  ``max_s`` or ``max_abs_v``, each optional) and passes on its own when none
  is supplied. Changing a bound changes the verdict, never the value.
* A measurement the waveform does not support is a *failed measurement*:
  ``value`` is ``None``, ``passed`` is ``False`` and ``reason`` says what was
  missing -- a cell that does not latch, an expected response missing from
  its operation window, a sweep that never reaches its trip point. It is
  never an exception and never a pass.
* A call that does not describe the measurement -- malformed or non-finite
  samples, a trace that does not span the window asked of it, an invalid
  state, direction or bound, an operation window without exactly one active
  clock edge -- raises :class:`GraderError` before anything is graded.

Samples are ``(x, y)`` pairs, sorted by ``x`` on entry (a repeated ``x`` is
refused) and linearly interpolated in between, so a crossing time or a
sampled value is exact for a piecewise-linear waveform.

Measurements
------------

Butterfly SNM (``butterfly_snm``, V)
  ``curve_a`` and ``curve_b`` are the two storage nodes' transfer curves,
  each ``y = f(x)`` falling from the supply rail to ground, swept separately
  so a mismatch draw is graded as drawn. The cell's operating points are the
  fixed points of ``f_B(f_A(x)) = x``; a bistable cell has three (two stable
  and one metastable), fewer is a failed measurement, and should a noisy
  sweep leave more, the outermost are the stable states and the one nearest
  their midpoint the metastable point. The noise margin of a lobe is the
  side of the largest axis-aligned square between the two curves (Seevinck
  et al., JSSC 1987): with ``u = (x - y) / sqrt(2)`` and
  ``v = (x + y) / sqrt(2)``, the greatest ``|v_A(u) - v_B'(u)|`` over the lobe
  divided by ``sqrt(2)``, where ``B'`` is curve B mirrored about ``y = x``,
  evaluated at every knot of either curve. The reported value is the
  limiting lobe, the smaller of the two.

Dynamic SNM (``dynamic_snm``, V)
  A disturbance of ``amplitude_v`` (its voltage: the bitline level imposed on
  the cell during a read-like access, for instance) for ``pulse_width_s``,
  then ``recovery_window_s`` to settle; one :class:`Disturbance` per
  amplitude, each carrying the cell's ``Q - QB`` trace from the pulse start
  to the end of the recovery window. The state is
  *retained* at an amplitude iff, once the recovery window has passed,
  ``Q - QB`` has the stored polarity with at least ``resolved_v`` across it:
  what the cell ends up holding, not how far it swung during the pulse. The
  margin is the largest retained amplitude -- the margin itself when the
  sweep brackets the loss of the state, a lower bound when every amplitude
  was retained (``detail["saturated"]``). A cell already lost at the
  smallest amplitude, or retained and lost out of order, is a failed
  measurement.

Write-trip margin (``write_trip_margin``, V)
  One :class:`TripSample` per write attempt over a sweep of the stimulus,
  each on a cell that first holds the state opposite ``written_state``. An
  attempt *flips* iff ``Q - QB`` has the written
  polarity with at least ``resolved_v`` across it both at the end of the
  write pulse and once settled: a flip that reverts is not a write. The trip
  point is the last stimulus that still flips (``detail["trip_stimulus_v"]``;
  ``detail["bracket_v"]`` brackets the continuous trip point with the first
  stimulus that does not, ``None`` when the sweep saturates). The margin is
  the trip point's distance from the reference rail ``reference_v``,
  positive towards the flipping end: ``trip - reference_v`` when the cell
  flips below the trip point (``flips_below``, a bitline-low-level sweep
  referenced to VSS) and ``reference_v - trip`` when it flips above it (a
  wordline-high-level sweep referenced to VDD). Positive means writable; a
  cell that flips at no swept stimulus has no trip point and fails the
  measurement. sg13g2-sram's write signoff grades the first polarity with
  the write driver's pin voltage as the reference; here the rail is the
  caller's.

Sense-amplifier differential split (``sa_differential_split``, V)
  ``bl`` and ``blb`` are the sense amplifier's two inputs in that order,
  ``bl`` on the Q side (the bitline a stored 0 pulls down). The value is the
  signed differential ``V(bl) - V(blb)`` at the observation point: a time
  (``at_s``) or the first crossing of a strobe trace (``strobe`` at
  ``strobe_level_v`` in ``strobe_direction``), the sense-enable edge. A
  positive value favours a stored 1. The bound is on the differential in
  favour of ``stored_state`` -- its polarity times the value -- which must
  reach ``min_v``.

Sense-amplifier offset (``sa_offset``, V)
  ``samples`` are ``(vin, vout)`` pairs of one differential-input sweep:
  ``vin = V(IN+) - V(IN-)`` and ``vout = V(OUT) - V(OUTB)``, OUT being the
  side that rises for a positive input. Decision rule: the amplifier decides
  1 when ``vout >= resolve_v``, 0 when ``vout <= -resolve_v``, and nothing in
  between. The sweep must decide 0, then (optionally) nothing, then 1; the
  input-referred offset is where ``vout`` crosses zero. The decisions only
  bracket it: ``detail["bracket_v"]`` is ``[last 0, first 1]``. The crossing
  is then located on the sampled segments inside that bracket, interpolating
  linearly on the one segment where ``vout`` changes sign, so unresolved
  samples between the decisions are never skipped;
  ``detail["crossing_segment_v"]`` is that segment's ``[vin_lo, vin_hi]`` and
  its width is the resolution. A bracket whose samples change sign more than
  once (a non-monotone ``vout``) has no single offset and is a failed
  measurement. A positive offset means every input below it reads 0. The
  bound is on the offset's magnitude, ``max_abs_v``.

Clock-to-response timing (``read_timing`` and ``write_timing``, s)
  Both measure from the active clock crossing (``clock_signal`` at
  ``clock_level_v`` in ``clock_direction``) to the expected response
  crossing (``response_signal`` at ``response_level_v`` in
  ``response_direction``) inside one operation window, ``window = (start,
  end)``: the read output ``DOUT`` for a read, and for a write the
  completion signal the fixture names -- the macro has no acknowledge pin,
  so a write bench declares its own probe and passes its name. The window
  must hold exactly one active clock edge, and both traces must span it.
  The response must still be on its pre-transition side of the level when
  the clock crosses. It must cross once in the expected direction after the
  edge and stay at or beyond the level until the window ends. A response
  already at its target level, missing from the window, or returning to the
  pre-transition side inside the window is a failed measurement. For a
  response that crosses more than once, ``detail["response_crossings_s"]``
  lists the crossing times. The delay is ``t(response crossing) - t(clock crossing)``.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from itertools import pairwise
from typing import NamedTuple

__all__ = [
    "Bound",
    "Disturbance",
    "Grade",
    "GraderError",
    "TripSample",
    "butterfly_snm",
    "crossings",
    "dynamic_snm",
    "read_timing",
    "sa_differential_split",
    "sa_offset",
    "value_at",
    "write_timing",
    "write_trip_margin",
]

Samples = Sequence[tuple[float, float]]

DIRECTIONS = ("rising", "falling")

_SQRT2 = math.sqrt(2.0)
_TIME_SLACK = 1e-9
_VTC_RISE_FRACTION = 1e-9
_EDGE_ROOT_FRACTION = 1e-3
_ROOT_MERGE_FRACTION = 0.005
# Composition residual, as a fraction of the sweep, below which two curves coincide.
_COINCIDENT_FRACTION = 1e-9


class GraderError(ValueError):
    """The call does not describe the measurement: malformed or non-finite
    samples, a trace too short for the window asked of it, an invalid state,
    direction or bound, or an operation window without exactly one active
    clock edge. Raised before anything is graded."""


class Bound(NamedTuple):
    """What a measured value must satisfy: ``kind`` is ``min`` (value >=
    bound), ``max`` (value <= bound) or ``max_abs`` (|value| <= bound)."""

    kind: str
    value: float

    def holds(self, value: float) -> bool:
        if self.kind == "min":
            return value >= self.value
        if self.kind == "max":
            return value <= self.value
        return abs(value) <= self.value

    def complaint(self, quantity: str, value: float, unit: str) -> str:
        """Why ``value`` of ``quantity`` fails, as a :class:`Grade` reason."""
        if self.kind == "min":
            return (
                f"{quantity} is {_num(value)} {unit}, below the minimum {_num(self.value)} {unit}"
            )
        return f"{quantity} is {_num(value)} {unit}, above the maximum {_num(self.value)} {unit}"


@dataclass(frozen=True)
class Grade:
    """One grader's result.

    ``value`` is the measurement in ``unit`` (``V`` or ``s``), or ``None``
    for a failed measurement; ``passed`` is the verdict, ``False`` whenever
    ``value`` is ``None``; ``bound`` is the bound it was graded against;
    ``reason`` is empty for a pass and says what failed otherwise; ``detail``
    carries the extraction's own numbers (lobes, brackets, crossing times).
    """

    measurement: str
    value: float | None
    unit: str
    passed: bool
    bound: Bound | None
    reason: str = ""
    detail: dict[str, object] = field(default_factory=dict)


class Disturbance(NamedTuple):
    """One dynamic-SNM disturbance: its ``amplitude_v`` and the cell's
    ``Q - QB`` trace from the start of the pulse to the end of the recovery
    window."""

    amplitude_v: float
    trace: Samples


class TripSample(NamedTuple):
    """One write attempt at stimulus ``stimulus_v``: the cell's ``Q - QB``
    before the attempt, at the end of the write pulse and once settled."""

    stimulus_v: float
    before_v: float
    at_pulse_end_v: float
    final_v: float


def _num(x: float) -> str:
    return f"{x:.6g}"


def _number(value: object, what: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise GraderError(f"{what} must be a finite number, got {value!r}")
    return float(value)


def _positive(value: object, what: str) -> float:
    number = _number(value, what)
    if number <= 0.0:
        raise GraderError(f"{what} must be positive, got {_num(number)}")
    return number


def _non_negative(value: object, what: str) -> float:
    number = _number(value, what)
    if number < 0.0:
        raise GraderError(f"{what} must not be negative, got {_num(number)}")
    return number


def _state(state: object, what: str) -> int:
    if isinstance(state, bool) or not isinstance(state, int) or state not in (0, 1):
        raise GraderError(f"{what} must be 0 or 1, got {state!r}")
    return state


def _direction(direction: object, what: str) -> str:
    if direction not in DIRECTIONS:
        raise GraderError(f"{what} must be 'rising' or 'falling', got {direction!r}")
    return str(direction)


def _signal(name: object, what: str) -> str:
    if not isinstance(name, str) or not name.strip():
        raise GraderError(f"{what} must name the trace's signal, got {name!r}")
    return name


def _bound(kind: str, value: object, what: str) -> Bound | None:
    return None if value is None else Bound(kind, _number(value, what))


def _window(window: object) -> tuple[float, float]:
    try:
        start, end = window
    except (TypeError, ValueError):
        raise GraderError(
            f"window must be a (start, end) pair of times in seconds, got {window!r}"
        ) from None
    start = _number(start, "window start")
    end = _number(end, "window end")
    if not start < end:
        raise GraderError(f"window must start before it ends, got [{_num(start)}, {_num(end)}) s")
    return start, end


def _samples(samples: object, what: str, minimum: int = 2) -> list[tuple[float, float]]:
    """Validate ``(x, y)`` samples and sort them by ``x``."""
    try:
        pairs = list(samples)
    except TypeError:
        raise GraderError(
            f"{what} must be a sequence of (x, y) pairs, got {type(samples).__name__}"
        ) from None
    if len(pairs) < minimum:
        raise GraderError(f"{what} needs at least {minimum} samples, got {len(pairs)}")
    out = []
    for index, pair in enumerate(pairs):
        try:
            x, y = pair
        except (TypeError, ValueError):
            raise GraderError(f"{what}[{index}] must be an (x, y) pair, got {pair!r}") from None
        out.append((_number(x, f"{what}[{index}] x"), _number(y, f"{what}[{index}] y")))
    out.sort(key=lambda pair: pair[0])
    for index in range(1, len(out)):
        if out[index][0] == out[index - 1][0]:
            raise GraderError(
                f"{what} repeats x = {_num(out[index][0])}: samples must have distinct x values"
            )
    return out


def _distinct(rows: Sequence[tuple], what: str) -> None:
    """Refuse a sweep whose sorted first column repeats a value."""
    for row, following in pairwise(rows):
        if row[0] == following[0]:
            raise GraderError(
                f"{what} {_num(row[0])} V is sampled twice: sweep values must be distinct"
            )


def _covers(curve: Sequence[tuple[float, float]], t: float) -> bool:
    slack = _TIME_SLACK * abs(t)
    return curve[0][0] <= t + slack and curve[-1][0] >= t - slack


def _spanning(curve: Sequence[tuple[float, float]], start: float, end: float, what: str) -> None:
    """Raise unless ``curve`` spans ``[start, end]``, to within round-off."""
    slack = _TIME_SLACK * max(abs(start), abs(end))
    if curve[0][0] > start + slack or curve[-1][0] < end - slack:
        raise GraderError(
            f"{what} spans {_num(curve[0][0])} s .. {_num(curve[-1][0])} s, "
            f"not {_num(start)} s .. {_num(end)} s"
        )


def _interp(curve: Sequence[tuple[float, float]], x: float) -> float:
    """``y`` at ``x`` on a curve sorted by ``x``: linear between samples, held
    at the end values outside them."""
    if x <= curve[0][0]:
        return curve[0][1]
    if x >= curve[-1][0]:
        return curve[-1][1]
    lo, hi = 0, len(curve) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if curve[mid][0] <= x:
            lo = mid
        else:
            hi = mid
    (x0, y0), (x1, y1) = curve[lo], curve[hi]
    return y0 if x1 == x0 else y0 + (y1 - y0) * (x - x0) / (x1 - x0)


def _crossings(
    curve: Sequence[tuple[float, float]],
    level: float,
    direction: str,
    start: float,
    end: float,
    *,
    departing: bool = False,
) -> list[float]:
    """Count equality on arrival by default, or on departure when requested."""
    out = []
    for (t0, v0), (t1, v1) in pairwise(curve):
        if departing:
            crossed = v0 <= level < v1 if direction == "rising" else v0 >= level > v1
        else:
            crossed = v0 < level <= v1 if direction == "rising" else v0 > level >= v1
        if crossed:
            t = t0 + (t1 - t0) * (level - v0) / (v1 - v0)
            if start <= t < end:
                out.append(t)
    return out


def _first(flags: Sequence[bool], wanted: bool) -> int | None:
    """Index of the first flag equal to ``wanted``, or ``None``."""
    try:
        return list(flags).index(wanted)
    except ValueError:
        return None


def _flags(flags: Sequence[bool]) -> str:
    return "".join("1" if flag else "0" for flag in flags)


def _finish(
    measurement: str,
    value: float | None,
    unit: str,
    bound: Bound | None,
    *,
    reason: str = "",
    detail: dict[str, object] | None = None,
    checked: float | None = None,
    quantity: str = "value",
) -> Grade:
    """Assemble the :class:`Grade`: a ``None`` value is a failed measurement
    whatever the bound; otherwise the bound (against ``checked``, by default
    the value) decides."""
    detail = {} if detail is None else detail
    if value is None:
        return Grade(measurement, None, unit, False, bound, reason, detail)
    compared = value if checked is None else checked
    if bound is not None and not bound.holds(compared):
        return Grade(
            measurement,
            value,
            unit,
            False,
            bound,
            bound.complaint(quantity, compared, unit),
            detail,
        )
    return Grade(measurement, value, unit, True, bound, "", detail)


def crossings(
    trace: Samples,
    level: float,
    direction: str,
    start: float | None = None,
    end: float | None = None,
) -> list[float]:
    """Times where ``trace`` crosses ``level`` in ``direction`` (``'rising'``
    or ``'falling'``), linearly interpolated and kept to the half-open
    ``[start, end)`` (the whole trace when both are ``None``). A sample that
    lands exactly on the level belongs to the crossing arriving at it: a
    rising crossing is a sample below the level followed by one at or above
    it."""
    curve = _samples(trace, "trace")
    return _crossings(
        curve,
        _number(level, "level"),
        _direction(direction, "direction"),
        -math.inf if start is None else _number(start, "start"),
        math.inf if end is None else _number(end, "end"),
    )


def value_at(trace: Samples, t: float) -> float:
    """The trace's value at time ``t``, linear between samples. A ``t``
    outside the trace is a :class:`GraderError`, never an extrapolation."""
    curve = _samples(trace, "trace")
    when = _number(t, "t")
    if not _covers(curve, when):
        raise GraderError(
            f"{_num(when)} s lies outside the trace, which spans "
            f"{_num(curve[0][0])} s .. {_num(curve[-1][0])} s"
        )
    return _interp(curve, when)


def _vtc(samples: object, what: str) -> list[tuple[float, float]]:
    curve = _samples(samples, what, minimum=3)
    span = max(y for _, y in curve) - min(y for _, y in curve)
    allowed = span * _VTC_RISE_FRACTION
    for (x0, y0), (x1, y1) in pairwise(curve):
        if y1 - y0 > allowed:
            raise GraderError(
                f"{what} must not rise with its input: {_num(y0)} V at x = {_num(x0)} V, "
                f"{_num(y1)} V at x = {_num(x1)} V (an inverter's transfer curve only falls)"
            )
    return curve


def _composition_residuals(
    a: Sequence[tuple[float, float]], b: Sequence[tuple[float, float]]
) -> tuple[list[float], list[float]]:
    """The sweep points and residuals ``f_B(f_A(x)) - x`` of the composed
    curve. The composition is piecewise linear, and its breakpoints are A's
    knots and every ``x`` where A's output passes a knot of B, so those are
    the points sampled: the result does not depend on which curve is A, nor
    on collinear knots."""
    points = {x for x, _ in a}
    for (x0, y0), (x1, y1) in pairwise(a):
        for knot, _ in b:
            if y0 != y1 and min(y0, y1) < knot < max(y0, y1):
                points.add(x0 + (x1 - x0) * (knot - y0) / (y1 - y0))
    xs = sorted(points)
    return xs, [_interp(b, _interp(a, x)) - x for x in xs]


def _fixed_points(
    a: Sequence[tuple[float, float]], b: Sequence[tuple[float, float]]
) -> list[float]:
    """``x`` where ``f_B(f_A(x)) = x``, from forward interpolation of the two
    curves only -- never a sorted inverse table, which is ill-conditioned on
    a VTC's flat rails (gf180-sram's snm_extract.py). A root within
    ``_EDGE_ROOT_FRACTION`` of the output span at either end of the sweep is
    kept even without a sign change, and roots closer than
    ``_ROOT_MERGE_FRACTION`` of the sweep are one."""
    xs, h = _composition_residuals(a, b)
    roots = []
    for i in range(len(xs) - 1):
        x0, h0 = xs[i], h[i]
        x1, h1 = xs[i + 1], h[i + 1]
        if h0 == 0.0:
            roots.append(x0)
        elif (h0 > 0.0) != (h1 > 0.0):
            roots.append(x0 + (x1 - x0) * h0 / (h0 - h1))
    if h[-1] == 0.0:
        roots.append(xs[-1])
    y_span = max(y for _, y in a) - min(y for _, y in a)
    edge = max(y_span * _EDGE_ROOT_FRACTION, 1e-6)
    if abs(h[0]) <= edge and (not roots or roots[0] != xs[0]):
        roots.insert(0, xs[0])
    if abs(h[-1]) <= edge and (not roots or roots[-1] != xs[-1]):
        roots.append(xs[-1])
    merge = max((a[-1][0] - a[0][0]) * _ROOT_MERGE_FRACTION, 1e-9)
    merged = []
    for root in roots:
        if not merged or root - merged[-1] > merge:
            merged.append(root)
    return merged


def _lobe(
    curve_a: Sequence[tuple[float, float]],
    mirrored_b: Sequence[tuple[float, float]],
    u_from: float,
    u_to: float,
    side: float,
) -> float:
    """The largest square between the two curves for ``u`` in
    ``[u_from, u_to]``, where ``side`` is +1 when curve A is the upper curve
    (the low lobe) and -1 when the mirrored B is (the high lobe)."""
    knots = sorted(
        {u_from, u_to}
        | {u for u, _ in curve_a if u_from <= u <= u_to}
        | {u for u, _ in mirrored_b if u_from <= u <= u_to}
    )
    widest = max(side * (_interp(curve_a, u) - _interp(mirrored_b, u)) for u in knots)
    return max(0.0, widest) / _SQRT2


def butterfly_snm(curve_a: Samples, curve_b: Samples, *, min_v: float | None = None) -> Grade:
    """The static noise margin of a bitcell in volts: the limiting (smaller)
    butterfly lobe of its two storage nodes' transfer curves, each a
    sequence of ``(input, output)`` volts. See the module docstring."""
    a = _vtc(curve_a, "curve_a")
    b = _vtc(curve_b, "curve_b")
    bound = _bound("min", min_v, "min_v")
    xs, residuals = _composition_residuals(a, b)
    if max(abs(r) for r in residuals) <= max(xs[-1] - xs[0], 1e-9) * _COINCIDENT_FRACTION:
        return _finish(
            "butterfly_snm",
            None,
            "V",
            bound,
            reason=(
                "the paired curves compose to the identity over the whole sweep (f_B(f_A(x)) = x "
                "everywhere): the two curves coincide, so there is no butterfly lobe to measure"
            ),
            detail={"fixed_points_v": []},
        )
    roots = _fixed_points(a, b)
    detail: dict[str, object] = {"fixed_points_v": roots}
    if len(roots) < 3:
        count = len(roots)
        return _finish(
            "butterfly_snm",
            None,
            "V",
            bound,
            reason=(
                f"the paired curves have {count} fixed point{'s' if count != 1 else ''}, not the 3 "
                "of a bistable cell: there is no butterfly lobe to measure"
            ),
            detail=detail,
        )
    x_lo, x_hi = roots[0], roots[-1]
    x_mid = min(roots[1:-1], key=lambda root: abs(root - (x_lo + x_hi) / 2))
    turned_a = sorted(((x - y) / _SQRT2, (x + y) / _SQRT2) for x, y in a)
    mirrored_b = sorted(((y - x) / _SQRT2, (x + y) / _SQRT2) for x, y in b)
    u_lo, u_mid, u_hi = ((x - _interp(a, x)) / _SQRT2 for x in (x_lo, x_mid, x_hi))
    low = _lobe(turned_a, mirrored_b, u_lo, u_mid, 1.0)
    high = _lobe(turned_a, mirrored_b, u_mid, u_hi, -1.0)
    detail["lobe_low_v"] = low
    detail["lobe_high_v"] = high
    return _finish("butterfly_snm", min(low, high), "V", bound, detail=detail, quantity="SNM")


def dynamic_snm(
    disturbances: Iterable[Disturbance],
    *,
    stored_state: int,
    pulse_start_s: float,
    pulse_width_s: float,
    recovery_window_s: float,
    resolved_v: float,
    min_v: float | None = None,
) -> Grade:
    """The dynamic noise margin of a cell storing ``stored_state`` in volts:
    the largest disturbance amplitude whose state it still retains. Each
    disturbance is a :class:`Disturbance` (or an ``(amplitude_v, trace)``
    pair) whose ``Q - QB`` trace spans the pulse, which starts at
    ``pulse_start_s`` and lasts ``pulse_width_s``, and the
    ``recovery_window_s`` after it. See the module docstring."""
    state = _state(stored_state, "stored_state")
    polarity = 1.0 if state else -1.0
    start = _number(pulse_start_s, "pulse_start_s")
    width = _positive(pulse_width_s, "pulse_width_s")
    recovery = _non_negative(recovery_window_s, "recovery_window_s")
    resolved = _positive(resolved_v, "resolved_v")
    bound = _bound("min", min_v, "min_v")
    pulse_end = start + width
    recovered = pulse_end + recovery
    rows = []
    for index, item in enumerate(disturbances):
        try:
            amplitude_v, trace = Disturbance(*item)
        except TypeError:
            raise GraderError(
                f"disturbances[{index}] must be a Disturbance of (amplitude_v, trace), got {item!r}"
            ) from None
        amplitude = _number(amplitude_v, f"disturbances[{index}] amplitude_v")
        curve = _samples(trace, f"disturbances[{index}] trace")
        _spanning(curve, start, recovered, f"the trace of the {_num(amplitude)} V disturbance")
        rows.append((amplitude, curve))
    if not rows:
        raise GraderError("dynamic_snm needs at least one disturbance")
    rows.sort(key=lambda row: row[0])
    _distinct(rows, "disturbance amplitude")
    amplitudes = [row[0] for row in rows]
    uninitialised = [polarity * _interp(curve, start) < resolved for _, curve in rows]
    retained = [
        not bad and polarity * _interp(curve, recovered) >= resolved
        for bad, (_, curve) in zip(uninitialised, rows)
    ]
    detail: dict[str, object] = {
        "amplitudes_v": amplitudes,
        "retained": _flags(retained),
        "at_pulse_end_v": [_interp(curve, pulse_end) for _, curve in rows],
        "excursion_v": [min(polarity * v for _, v in curve) for _, curve in rows],
        "stored_state": state,
        "pulse_width_s": width,
        "recovery_window_s": recovery,
    }
    if any(uninitialised):
        bad_amps = [amp for amp, bad in zip(amplitudes, uninitialised) if bad]
        detail["uninitialised_amplitudes_v"] = bad_amps
        return _finish(
            "dynamic_snm",
            None,
            "V",
            bound,
            reason=(
                "the cell does not hold the requested state at the pulse start "
                f"({_num(start)} s) in the trace of the "
                f"{', '.join(_num(amp) + ' V' for amp in bad_amps)} disturbance"
                f"{'s' if len(bad_amps) != 1 else ''}: the disturbance was not applied to "
                f"a cell storing {state}"
            ),
            detail=detail,
        )
    first_lost = _first(retained, False)
    if first_lost == 0:
        return _finish(
            "dynamic_snm",
            None,
            "V",
            bound,
            reason=(
                f"the stored state is already lost at the smallest disturbance amplitude "
                f"{_num(amplitudes[0])} V: the margin lies below the swept range"
            ),
            detail=detail,
        )
    if first_lost is not None and any(retained[first_lost:]):
        again = first_lost + retained[first_lost:].index(True)
        return _finish(
            "dynamic_snm",
            None,
            "V",
            bound,
            reason=(
                f"retention is not monotone in the disturbance amplitude: lost at "
                f"{_num(amplitudes[first_lost])} V, retained at {_num(amplitudes[again])} V, "
                "so there is no single margin"
            ),
            detail=detail,
        )
    margin = amplitudes[-1] if first_lost is None else amplitudes[first_lost - 1]
    detail["saturated"] = first_lost is None
    return _finish("dynamic_snm", margin, "V", bound, detail=detail, quantity="dynamic SNM")


def write_trip_margin(
    samples: Iterable[TripSample],
    *,
    written_state: int,
    reference_v: float,
    resolved_v: float,
    flips_below: bool = True,
    min_v: float | None = None,
) -> Grade:
    """The write-trip margin of a cell written to ``written_state``, in volts:
    the last sweep stimulus that still flips it, measured from the rail
    ``reference_v``. Each sample is a :class:`TripSample` (or a
    ``(stimulus_v, before_v, at_pulse_end_v, final_v)`` tuple) of ``Q - QB``
    volts. See the module docstring."""
    state = _state(written_state, "written_state")
    polarity = 1.0 if state else -1.0
    reference = _number(reference_v, "reference_v")
    resolved = _positive(resolved_v, "resolved_v")
    if not isinstance(flips_below, bool):
        raise GraderError(f"flips_below must be True or False, got {flips_below!r}")
    bound = _bound("min", min_v, "min_v")
    rows = []
    for index, item in enumerate(samples):
        try:
            item = TripSample(*item)
        except TypeError:
            raise GraderError(
                f"samples[{index}] must be a TripSample of (stimulus_v, before_v, "
                f"at_pulse_end_v, final_v), got {item!r}"
            ) from None
        rows.append(
            tuple(
                _number(value, f"samples[{index}] {name}")
                for name, value in zip(TripSample._fields, item)
            )
        )
    if not rows:
        raise GraderError("write_trip_margin needs at least one sample")
    rows.sort()
    _distinct(rows, "write stimulus")
    stimuli = [row[0] for row in rows]
    detail: dict[str, object] = {
        "stimuli_v": stimuli,
        "written_state": state,
        "reference_v": reference,
        "flips_below": flips_below,
    }
    for stimulus, before, _, _ in rows:
        if -polarity * before < resolved:
            return _finish(
                "write_trip_margin",
                None,
                "V",
                bound,
                reason=(
                    f"the cell does not hold the initial state before the write attempt at "
                    f"stimulus {_num(stimulus)} V (Q - QB = {_num(before)} V): every attempt must "
                    "start from the state opposite the written one"
                ),
                detail=detail,
            )
    flips = [
        polarity * end >= resolved and polarity * final >= resolved for _, _, end, final in rows
    ]
    detail["flips"] = _flags(flips)
    order = list(range(len(rows))) if flips_below else list(range(len(rows) - 1, -1, -1))
    ordered = [flips[i] for i in order]
    first_miss = _first(ordered, False)
    if first_miss == 0:
        return _finish(
            "write_trip_margin",
            None,
            "V",
            bound,
            reason=(
                f"the cell does not change state at any swept stimulus ({_num(stimuli[0])} V .. "
                f"{_num(stimuli[-1])} V): the margin is not positive"
            ),
            detail=detail,
        )
    if first_miss is not None and any(ordered[first_miss:]):
        flipped_again = order[first_miss + ordered[first_miss:].index(True)]
        return _finish(
            "write_trip_margin",
            None,
            "V",
            bound,
            reason=(
                f"the state change is not monotone in the stimulus: no change at "
                f"{_num(stimuli[order[first_miss]])} V but a change at "
                f"{_num(stimuli[flipped_again])} V, so there is no single trip point"
            ),
            detail=detail,
        )
    if first_miss is None:
        trip, beyond, saturated = stimuli[order[-1]], None, True
    else:
        trip, beyond, saturated = stimuli[order[first_miss - 1]], stimuli[order[first_miss]], False
    detail["trip_stimulus_v"] = trip
    detail["bracket_v"] = [trip, beyond] if flips_below else [beyond, trip]
    detail["saturated"] = saturated
    margin = trip - reference if flips_below else reference - trip
    return _finish(
        "write_trip_margin", margin, "V", bound, detail=detail, quantity="write-trip margin"
    )


def sa_differential_split(
    bl: Samples,
    blb: Samples,
    *,
    stored_state: int,
    at_s: float | None = None,
    strobe: Samples | None = None,
    strobe_level_v: float | None = None,
    strobe_direction: str = "rising",
    min_v: float | None = None,
) -> Grade:
    """The sense amplifier's signed input differential ``V(bl) - V(blb)`` in
    volts at the observation point -- the time ``at_s``, or the first
    ``strobe_direction`` crossing of the ``strobe`` trace at
    ``strobe_level_v`` (give exactly one). See the module docstring."""
    state = _state(stored_state, "stored_state")
    polarity = 1.0 if state else -1.0
    if (at_s is None) == (strobe is None):
        raise GraderError(
            "give exactly one observation point: at_s (a time) or strobe "
            "(the trace whose first crossing is the observation point)"
        )
    bound = _bound("min", min_v, "min_v")
    first = _samples(bl, "bl")
    second = _samples(blb, "blb")
    if strobe is None:
        when = _number(at_s, "at_s")
        how = f"at_s = {_num(when)} s"
    else:
        level = _number(strobe_level_v, "strobe_level_v")
        direction = _direction(strobe_direction, "strobe_direction")
        found = crossings(strobe, level, direction)
        if not found:
            raise GraderError(
                f"the strobe has no {direction} crossing at {_num(level)} V to observe at"
            )
        when, how = found[0], f"the first {direction} strobe crossing at {_num(level)} V"
    outside = [name for name, curve in (("bl", first), ("blb", second)) if not _covers(curve, when)]
    if outside:
        raise GraderError(
            f"{', '.join(outside)} do not span the observation point at {_num(when)} s: "
            "each input trace must cover it"
        )
    bl_value, blb_value = _interp(first, when), _interp(second, when)
    value = bl_value - blb_value
    detail: dict[str, object] = {
        "stored_state": state,
        "observation": how,
        "observed_at_s": when,
        "bl_v": bl_value,
        "blb_v": blb_value,
        "favouring_stored_state_v": polarity * value,
    }
    return _finish(
        "sa_differential_split",
        value,
        "V",
        bound,
        detail=detail,
        checked=polarity * value,
        quantity="the differential in favour of the stored state",
    )


def sa_offset(
    samples: Iterable[tuple[float, float]], *, resolve_v: float, max_abs_v: float | None = None
) -> Grade:
    """The sense amplifier's input-referred offset in volts: the input
    differential ``vin`` at which its output differential ``vout`` crosses
    zero, from ``(vin, vout)`` samples of one sweep. See the module
    docstring."""
    resolve = _positive(resolve_v, "resolve_v")
    bound = _bound("max_abs", max_abs_v, "max_abs_v")
    rows = _samples(samples, "samples")
    inputs = [x for x, _ in rows]
    decisions = "".join(
        "1" if out >= resolve else "0" if out <= -resolve else "?" for _, out in rows
    )
    detail: dict[str, object] = {
        "inputs_v": inputs,
        "outputs_v": [y for _, y in rows],
        "decisions": decisions,
        "resolve_v": resolve,
    }
    last_zero, first_one = decisions.rfind("0"), decisions.find("1")
    if last_zero < 0 or first_one < 0:
        return _finish(
            "sa_offset",
            None,
            "V",
            bound,
            reason=(
                f"the output decisions never change from 0 to 1 over the swept input range "
                f"{_num(inputs[0])} V .. {_num(inputs[-1])} V (decisions {decisions}): "
                "the offset lies outside it"
            ),
            detail=detail,
        )
    if (
        set(decisions[: last_zero + 1]) - {"0"}
        or set(decisions[last_zero + 1 : first_one]) - {"?"}
        or set(decisions[first_one:]) - {"1"}
    ):
        return _finish(
            "sa_offset",
            None,
            "V",
            bound,
            reason=(
                f"the output decisions are not monotone in the input differential: not all 0, "
                f"then unresolved, then 1 (decisions {decisions}): the offset is undefined"
            ),
            detail=detail,
        )
    # The decisions only bracket the crossing; locate it on the sampled
    # segments inside the bracket, so unresolved samples are not skipped.
    changes = [
        i for i in range(last_zero, first_one) if (rows[i][1] < 0.0) != (rows[i + 1][1] < 0.0)
    ]
    if len(changes) != 1:
        return _finish(
            "sa_offset",
            None,
            "V",
            bound,
            reason=(
                f"the output differential changes sign {len(changes)} times inside the decision "
                f"bracket {_num(rows[last_zero][0])} V .. {_num(rows[first_one][0])} V "
                f"(decisions {decisions}): one offset is not defined"
            ),
            detail=detail,
        )
    segment = changes[0]
    (x0, y0), (x1, y1) = rows[segment], rows[segment + 1]
    offset = x0 + (x1 - x0) * (0.0 - y0) / (y1 - y0)
    detail["bracket_v"] = [rows[last_zero][0], rows[first_one][0]]
    detail["crossing_segment_v"] = [x0, x1]
    return _finish(
        "sa_offset",
        offset,
        "V",
        bound,
        detail=detail,
        checked=abs(offset),
        quantity="offset magnitude",
    )


def _clock_to_response(
    measurement: str,
    clock: Samples,
    response: Samples,
    *,
    clock_signal: str,
    response_signal: str,
    window: tuple[float, float],
    clock_level_v: float,
    clock_direction: str,
    response_level_v: float,
    response_direction: str,
    max_s: float | None,
) -> Grade:
    clock_signal = _signal(clock_signal, "clock_signal")
    response_signal = _signal(response_signal, "response_signal")
    start, end = _window(window)
    clock_level = _number(clock_level_v, "clock_level_v")
    response_level = _number(response_level_v, "response_level_v")
    clock_direction = _direction(clock_direction, "clock_direction")
    response_direction = _direction(response_direction, "response_direction")
    bound = _bound("max", max_s, "max_s")
    clk = _samples(clock, f"the {clock_signal} trace")
    rsp = _samples(response, f"the {response_signal} trace")
    _spanning(clk, start, end, f"the {clock_signal} trace")
    _spanning(rsp, start, end, f"the {response_signal} trace")
    edges = _crossings(clk, clock_level, clock_direction, start, end)
    window_text = f"{_num(start)} s .. {_num(end)} s"
    if not edges:
        raise GraderError(
            f"no {clock_signal} {clock_direction} crossing at {_num(clock_level)} V within the "
            f"operation window {window_text}: the active clock edge is missing"
        )
    if len(edges) > 1:
        raise GraderError(
            f"{len(edges)} {clock_signal} {clock_direction} crossings within the operation window "
            f"{window_text}: it must hold exactly one operation"
        )
    t_clk = edges[0]
    detail: dict[str, object] = {
        "clock_signal": clock_signal,
        "response_signal": response_signal,
        "window_s": [start, end],
        "clock_level_v": clock_level,
        "clock_direction": clock_direction,
        "response_level_v": response_level,
        "response_direction": response_direction,
        "clock_crossing_s": t_clk,
    }
    rising = response_direction == "rising"
    at_edge = _interp(rsp, t_clk)
    already = at_edge >= response_level if rising else at_edge <= response_level
    at_edge_text = f"{_num(t_clk)} s"
    if already:
        return _finish(
            measurement,
            None,
            "s",
            bound,
            reason=(
                f"{response_signal} is already at {_num(at_edge)} V, "
                f"{'at or above' if rising else 'at or below'} the "
                f"{_num(response_level)} V crossing level, when {clock_signal} crosses at "
                f"{at_edge_text}: there is no {response_direction} transition in this "
                "operation to time"
            ),
            detail=detail,
        )
    hits = [t for t in _crossings(rsp, response_level, response_direction, start, end) if t > t_clk]
    if not hits:
        return _finish(
            measurement,
            None,
            "s",
            bound,
            reason=(
                f"no {response_signal} {response_direction} crossing at {_num(response_level)} V "
                f"after the {clock_signal} {clock_direction} crossing at {at_edge_text} within the "
                f"operation window {window_text}: the expected response is missing"
            ),
            detail=detail,
        )
    t_response = hits[0]
    reverse = "falling" if rising else "rising"
    returns = _crossings(rsp, response_level, reverse, t_clk, end, departing=True)
    if len(hits) > 1 or returns:
        crossing_times = sorted(hits + returns)
        detail["response_crossings_s"] = crossing_times
        times_text = ", ".join(f"{_num(t)} s" for t in crossing_times)
        return _finish(
            measurement,
            None,
            "s",
            bound,
            reason=(
                f"{response_signal} crosses {_num(response_level)} V {len(crossing_times)} times "
                f"after {clock_signal} crosses at {at_edge_text} within the operation window "
                f"{window_text} ({times_text}): expected one {response_direction} transition"
            ),
            detail=detail,
        )
    detail["response_crossing_s"] = t_response
    return _finish(measurement, t_response - t_clk, "s", bound, detail=detail, quantity="delay")


def read_timing(
    clock: Samples,
    response: Samples,
    *,
    window: tuple[float, float],
    clock_level_v: float,
    clock_direction: str,
    response_level_v: float,
    response_direction: str,
    response_signal: str = "DOUT",
    clock_signal: str = "CLK",
    max_s: float | None = None,
) -> Grade:
    """The clock-to-read-output delay ``t_clk_to_q`` in seconds: from the
    active clock crossing to a single ``DOUT`` crossing in the same operation
    window. A return across the level inside the window fails the measurement."""
    return _clock_to_response(
        "t_clk_to_q",
        clock,
        response,
        clock_signal=clock_signal,
        response_signal=response_signal,
        window=window,
        clock_level_v=clock_level_v,
        clock_direction=clock_direction,
        response_level_v=response_level_v,
        response_direction=response_direction,
        max_s=max_s,
    )


def write_timing(
    clock: Samples,
    response: Samples,
    *,
    window: tuple[float, float],
    clock_level_v: float,
    clock_direction: str,
    response_level_v: float,
    response_direction: str,
    response_signal: str,
    clock_signal: str = "CLK",
    max_s: float | None = None,
) -> Grade:
    """The clock-to-write-completion delay ``t_clk_to_write_complete`` in
    seconds: from the active clock crossing to a single crossing of the
    fixture's probe, named in ``response_signal``, in the same operation
    window. A return across the level inside the window fails the measurement."""
    return _clock_to_response(
        "t_clk_to_write_complete",
        clock,
        response,
        clock_signal=clock_signal,
        response_signal=response_signal,
        window=window,
        clock_level_v=clock_level_v,
        clock_direction=clock_direction,
        response_level_v=response_level_v,
        response_direction=response_direction,
        max_s=max_s,
    )
