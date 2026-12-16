"""Tests for sim/harness/sram_graders.py, the SRAM waveform graders.

Hermetic: every fixture here is synthetic and analytic -- piecewise-linear
traces with exact knots, a symmetric inverter whose butterfly square has a
closed form, a sense amplifier with a planted offset -- so each expected
value is known from the fixture's construction, never from the grader. Each
measurement has a passing fixture, a planted failing fixture (a cell that
does not latch, a write that never completes, a response missing from its
operation window) and the bound contract: a tighter bound on the unchanged
fixture flips the verdict and leaves the value alone. No PDK and no
simulator are needed.

Tolerances, and why each is what it is:

* ``EXACT`` (1e-12 V): the fixtures are piecewise linear between exact knots
  and the graders interpolate linearly, so only floating-point round-off
  remains.
* ``TIME`` (1e-15 s, one femtosecond): the same, for an interpolated
  crossing time.
* ``LARGEST_SQUARE`` (1e-3 V): the independent largest-square search steps
  its square's left edge over 900 points of a 1.8 V sweep (2 mV) and the
  grader itself sees a smooth curve only every 5 mV; the side is stationary
  at its maximum, so both cost far less than this.

Run: python3 sim/test_sram_graders.py   (or unittest / pytest discovery)
"""

from __future__ import annotations

import math
import sys
import unittest
from pathlib import Path
from typing import ClassVar

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from harness import sram_graders as graders

VDD = 1.8
EXACT = 1e-12
TIME = 1e-15
LARGEST_SQUARE = 1e-3


def ns(x: float) -> float:
    return x * 1e-9


def vtc(input_low: float, vdd: float = VDD, step: float | None = None) -> list[tuple[float, float]]:
    """A symmetric piecewise-linear inverter VTC: ``vdd`` up to ``input_low``,
    one straight segment to ``(vdd - input_low, 0)``, then 0. With ``step``
    the sweep carries samples every ``step`` V as a real ``.dc`` sweep would;
    without it only its knots. A pair of these has, in each lobe, the corner
    square ``[0, a] x [vdd - a, vdd]`` -- its lower-left corner is the mirror
    curve's knee ``(0, vdd - a)`` and its upper-right corner this curve's
    knee ``(a, vdd)`` -- so its SNM is exactly ``a``."""
    knots = {0.0, input_low, vdd - input_low, vdd}
    if step is not None:
        knots.update(i * step for i in range(round(vdd / step) + 1))
    span = vdd - 2 * input_low
    return [
        (
            x,
            vdd
            if x <= input_low
            else 0.0
            if x >= vdd - input_low
            else vdd - vdd * (x - input_low) / span,
        )
        for x in sorted(knots)
    ]


def logistic_vtc(
    vm: float, k: float, vdd: float = VDD, step: float = 0.005
) -> list[tuple[float, float]]:
    """The smooth VTC of gf180-sram's test_snm_extract.py,
    ``vdd / (1 + exp((x - vm) / k))``: centred on ``vm``, small-signal gain
    ``-vdd / (4 k)`` at its trip point, so a cross-coupled pair latches
    exactly while ``k < vdd / 4``. Sampled like a real ``.dc`` sweep."""
    n = round(vdd / step)
    return [(i * step, vdd / (1.0 + math.exp((i * step - vm) / k))) for i in range(n + 1)]


def largest_square(
    vm1: float, k1: float, vm2: float, k2: float, lobe: str, vdd: float = VDD, grid: int = 900
) -> float:
    """Independent oracle: the side of the largest axis-aligned square in one
    butterfly lobe, by brute force over the analytic curves. Curve A is
    ``y = f1(x)``; curve B is inverter 2 mirrored about ``y = x``,
    ``y = f2^-1(x)``. In the low lobe A is the upper curve, in the high lobe
    the lower. A square ``[p, p + s] x [q, q + s]`` fits between two falling
    curves iff ``q >= lower(p)`` and ``q + s <= upper(p + s)``, so the best
    ``q`` is ``lower(p)`` and the best ``s`` for each ``p`` is a bisection
    root; the answer is the maximum over a fine grid of ``p``.

    Use this comparison for the near-symmetric fixtures below. The analytic
    inverse can extend past the sampled mirror on strongly asymmetric pairs
    and overestimate the square that fits in the sampled lobe.
    """

    def fwd(x: float, vm: float, k: float) -> float:
        return vdd / (1.0 + math.exp((x - vm) / k))

    def inv(x: float, vm: float, k: float) -> float:
        y = min(max(x, 1e-12), vdd - 1e-12)
        return vm + k * math.log((vdd - y) / y)

    if lobe == "low":

        def upper(x: float) -> float:
            return fwd(x, vm1, k1)

        def lower(x: float) -> float:
            return inv(x, vm2, k2)

    else:

        def upper(x: float) -> float:
            return inv(x, vm2, k2)

        def lower(x: float) -> float:
            return fwd(x, vm1, k1)

    best = 0.0
    for i in range(grid + 1):
        p = vdd * i / grid
        base = lower(p)
        lo, hi = 0.0, vdd - p
        for _ in range(50):
            s = (lo + hi) / 2
            if upper(p + s) - base >= s:
                lo = s
            else:
                hi = s
        best = max(best, lo)
    return best


PULSE_START = ns(1.0)
PULSE_WIDTH = ns(1.0)
RECOVERY = ns(2.0)
PULSE_END = PULSE_START + PULSE_WIDTH
RECOVERED = PULSE_END + RECOVERY
SETTLED = 1.2
RESOLVED = 0.8
CRITICAL = 0.6
DYNAMIC_SETTINGS = {
    "stored_state": 1,
    "pulse_start_s": PULSE_START,
    "pulse_width_s": PULSE_WIDTH,
    "recovery_window_s": RECOVERY,
    "resolved_v": RESOLVED,
}
AMPLITUDES = [round(0.1 * i, 6) for i in range(10)]


def disturbance(amplitude: float, critical: float = CRITICAL) -> graders.Disturbance:
    """``Q - QB`` of a cell storing 1 through a disturbance of ``amplitude``
    V (a bitline pulse of ``PULSE_WIDTH``, then ``RECOVERY`` to settle). The
    differential falls linearly to ``1.2 - 2.3 A`` at the end of the pulse --
    0.05 V at A = 0.5 V: outside the resolved band, not yet flipped -- and is
    back at 1.2 V when the recovery window ends. At ``A >= critical`` the
    cell has flipped instead and ends at -1.2 V."""
    if amplitude < critical:
        dip = SETTLED - 2.3 * amplitude
        return graders.Disturbance(
            amplitude, [(PULSE_START, SETTLED), (PULSE_END, dip), (RECOVERED, SETTLED)]
        )
    return graders.Disturbance(
        amplitude, [(PULSE_START, SETTLED), (PULSE_END, -0.3), (RECOVERED, -SETTLED)]
    )


DYNAMIC_SWEEP = [disturbance(a) for a in AMPLITUDES]

LEVELS = [round(0.1 * i, 6) for i in range(10)]
TRIP = 0.6


def write_attempt(
    level: float, trip: float = TRIP, *, reverted: bool = False, before: float = SETTLED
) -> graders.TripSample:
    """A write-0 attempt with the bitline held at ``level`` V, on a cell
    storing 1 (``Q - QB = before``). The cell flips -- to -1.2 V by the end
    of the write pulse and -1.2 V settled -- iff ``level < trip``. With
    ``reverted`` the pulse-end sample shows the flip but the cell is back at
    1.2 V when it settles."""
    if level < trip:
        return graders.TripSample(level, before, -SETTLED, SETTLED if reverted else -SETTLED)
    return graders.TripSample(level, before, 1.1, SETTLED)


TRIP_SWEEP = [write_attempt(level) for level in LEVELS]
WRITE_SETTINGS = {"written_state": 0, "reference_v": 0.0, "resolved_v": RESOLVED}
WORDLINE_LEVELS = [round(0.1 * i, 6) for i in range(8, 19)]
WORDLINE_TRIP = 1.2


def wordline_write(level: float) -> graders.TripSample:
    """A write-0 whose swept stimulus is the wordline high level: the cell
    flips iff ``level >= WORDLINE_TRIP``."""
    flipped = level >= WORDLINE_TRIP
    return graders.TripSample(
        level, SETTLED, -SETTLED if flipped else 1.1, -SETTLED if flipped else SETTLED
    )


def bitlines(blb_falls_to: float, bl_droops_to: float = 1.75) -> tuple[list, list]:
    """BL and BLB of a read: both precharged at 1.8 V until 1 ns, then -- for
    a stored 1 -- BLB (the QB side) falls linearly to ``blb_falls_to`` and BL
    droops to ``bl_droops_to`` by 2 ns; both hold to 3 ns."""
    bl = [(ns(0), VDD), (ns(1), VDD), (ns(2), bl_droops_to), (ns(3), bl_droops_to)]
    blb = [(ns(0), VDD), (ns(1), VDD), (ns(2), blb_falls_to), (ns(3), blb_falls_to)]
    return bl, blb


SAE = [(ns(0), 0.0), (ns(1.4), 0.0), (ns(1.6), VDD), (ns(3), VDD)]
OFFSET_INPUTS = [-0.02, -0.01, -0.005, 0.0, 0.005, 0.01, 0.02]


def offset_sweep(
    vos: float, gain: float = 200.0, inputs: list[float] | None = None
) -> list[tuple[float, float]]:
    """Output differential against input differential of a sense amplifier
    with input-referred offset ``vos``: ``out = clamp(gain * (vin - vos))``
    to +/-1.8 V, for ``vin = V(IN+) - V(IN-)`` and ``out = V(OUT) - V(OUTB)``,
    OUT being the side that rises for a positive input."""
    return [
        (v, max(-VDD, min(VDD, gain * (v - vos))))
        for v in (OFFSET_INPUTS if inputs is None else inputs)
    ]


WINDOW = (ns(0.5), ns(9.5))
LEVEL = 0.9


def wave(breakpoints: list[tuple[float, float]], stop: float = 10.0) -> list[tuple[float, float]]:
    """A piecewise-linear waveform from its (ns, V) breakpoints, held to
    ``stop`` ns."""
    points = [(ns(t), v) for t, v in breakpoints]
    if ns(stop) > points[-1][0]:
        points.append((ns(stop), breakpoints[-1][1]))
    return points


CLOCK = wave([(0, 0), (1.0, 0), (1.04, VDD), (6.0, VDD), (6.04, 0)])
DOUT_RISE = wave([(0, 0), (1.35, 0), (1.55, VDD)])
DOUT_FALL = wave([(0, VDD), (1.35, VDD), (1.55, 0)])
WDONE = wave([(0, 0), (2.1, 0), (2.5, VDD)])
SLOW_DOUT = wave([(0, 0), (2.1, 0), (2.3, VDD)])
GLITCHING_RESPONSE = wave([(0, 0), (1.05, 0), (1.10, VDD), (1.15, 0), (2.1, 0), (2.3, VDD)])
TIMING = {"window": WINDOW, "clock_level_v": LEVEL, "clock_direction": "rising"}
READ = {"response_level_v": LEVEL, "response_direction": "rising"}
DEAD_CELL = [(0.0, VDD), (0.9, 1.35), (VDD, 0.9)]


class GraderTestCase(unittest.TestCase):
    def assertRefused(self, callable_, *args, detail: str = "", **kwargs):
        """``callable_`` raises :class:`graders.GraderError` naming ``detail``;
        returns the exception."""
        with self.assertRaises(graders.GraderError) as caught:
            callable_(*args, **kwargs)
        if detail:
            self.assertIn(detail, str(caught.exception))
        return caught.exception


class ButterflySnmTest(GraderTestCase):
    def test_symmetric_cell_measures_its_input_low_level(self):
        grade = graders.butterfly_snm(vtc(0.5), vtc(0.5), min_v=0.3)
        self.assertEqual(grade.measurement, "butterfly_snm")
        self.assertEqual(grade.unit, "V")
        self.assertAlmostEqual(grade.value, 0.5, delta=EXACT)
        self.assertTrue(grade.passed, grade.reason)
        self.assertEqual(grade.reason, "")
        for lobe in ("lobe_low_v", "lobe_high_v"):
            self.assertAlmostEqual(grade.detail[lobe], 0.5, delta=EXACT)
        low, mid, high = grade.detail["fixed_points_v"]
        self.assertAlmostEqual(low, 0.0, delta=EXACT)
        self.assertAlmostEqual(mid, VDD / 2, delta=EXACT)
        self.assertAlmostEqual(high, VDD, delta=EXACT)

    def test_value_does_not_depend_on_sample_density(self):
        knots = graders.butterfly_snm(vtc(0.5), vtc(0.5)).value
        dense = graders.butterfly_snm(vtc(0.5, step=0.01), vtc(0.5, step=0.01)).value
        self.assertAlmostEqual(knots, 0.5, delta=EXACT)
        self.assertAlmostEqual(dense, knots, delta=EXACT)

    def test_matches_an_independent_largest_square_search(self):
        cases = [
            (VDD / 2, 0.05, VDD / 2, 0.05),
            (VDD / 2, 0.15, VDD / 2, 0.15),
            (VDD / 2 - 0.10, 0.08, VDD / 2 + 0.10, 0.08),
        ]
        for vm1, k1, vm2, k2 in cases:
            with self.subTest(curves=(vm1, k1, vm2, k2)):
                grade = graders.butterfly_snm(logistic_vtc(vm1, k1), logistic_vtc(vm2, k2))
                for lobe in ("low", "high"):
                    self.assertAlmostEqual(
                        grade.detail[f"lobe_{lobe}_v"],
                        largest_square(vm1, k1, vm2, k2, lobe),
                        delta=LARGEST_SQUARE,
                    )
                self.assertEqual(
                    grade.value, min(grade.detail["lobe_low_v"], grade.detail["lobe_high_v"])
                )
                self.assertGreater(grade.value, 0.0)

    def test_limiting_lobe_is_the_smaller_one(self):
        matched = graders.butterfly_snm(vtc(0.5), vtc(0.5))
        self.assertEqual(matched.detail["lobe_low_v"], matched.detail["lobe_high_v"])
        self.assertEqual(matched.value, matched.detail["lobe_low_v"])
        skewed = graders.butterfly_snm(vtc(0.5), vtc(0.3))
        self.assertNotEqual(skewed.detail["lobe_low_v"], skewed.detail["lobe_high_v"])
        self.assertEqual(
            skewed.value, min(skewed.detail["lobe_low_v"], skewed.detail["lobe_high_v"])
        )

    def test_mismatch_between_the_half_cells_shrinks_the_margin(self):
        matched = graders.butterfly_snm(
            logistic_vtc(VDD / 2, 0.15), logistic_vtc(VDD / 2, 0.15)
        ).value
        previous = matched
        for offset in (0.05, 0.10, 0.20):
            with self.subTest(offset=offset):
                grade = graders.butterfly_snm(
                    logistic_vtc(VDD / 2 - offset, 0.15), logistic_vtc(VDD / 2 + offset, 0.15)
                )
                self.assertNotAlmostEqual(
                    grade.detail["lobe_low_v"], grade.detail["lobe_high_v"], places=4
                )
                self.assertLess(grade.value, previous)
                previous = grade.value
        self.assertLess(previous, matched)

    def test_value_does_not_depend_on_which_curve_is_passed_first(self):
        a = [(0, 1), (0.25, 0.75), (1, 0)]
        b = [(0, 1), (0.25, 1), (0.75, 0), (1, 0)]
        collinear = [(0, 1), (0.25, 0.75), (0.5, 0.5), (1, 0)]
        for name, first, second in (
            ("a, b", a, b),
            ("b, a", b, a),
            ("a with a collinear knot, b", collinear, b),
        ):
            with self.subTest(order=name):
                grade = graders.butterfly_snm(first, second, min_v=0.1)
                self.assertIsNotNone(grade.value, grade.reason)
                self.assertTrue(grade.passed, grade.reason)
                self.assertAlmostEqual(grade.value, 0.125, delta=EXACT)

    def test_coincident_curves_fail_the_measurement_without_a_bound(self):
        a = [(0, 1), (0.25, 0.75), (1, 0)]
        for bound in (None, 0.1):
            with self.subTest(min_v=bound):
                grade = graders.butterfly_snm(a, a, min_v=bound)
                self.assertIsNone(grade.value)
                self.assertFalse(grade.passed)
                self.assertIn("coincide", grade.reason)

    def test_planted_pairs_that_do_not_latch_fail_the_measurement(self):
        low_gain = DEAD_CELL
        for name, curve_a, curve_b in (
            ("piecewise-linear, gain -0.5", low_gain, low_gain),
            ("logistic, gain 0.45", logistic_vtc(VDD / 2, 1.0), logistic_vtc(VDD / 2, 1.0)),
        ):
            with self.subTest(curve=name):
                grade = graders.butterfly_snm(curve_a, curve_b, min_v=0.3)
                self.assertIsNone(grade.value)
                self.assertFalse(grade.passed)
                self.assertIn("1 fixed point, not the 3 of a bistable cell", grade.reason)
                self.assertEqual(len(grade.detail["fixed_points_v"]), 1)
                self.assertNotIn("lobe_low_v", grade.detail)

    def test_weak_cell_fails_its_bound_without_failing_the_measurement(self):
        grade = graders.butterfly_snm(vtc(0.2), vtc(0.2), min_v=0.3)
        self.assertAlmostEqual(grade.value, 0.2, delta=EXACT)
        self.assertFalse(grade.passed)
        self.assertIn("SNM is 0.2 V, below the minimum 0.3 V", grade.reason)

    def test_curves_are_sorted_before_grading(self):
        shuffled = list(reversed(vtc(0.5, step=0.25)))
        self.assertEqual(
            graders.butterfly_snm(shuffled, vtc(0.5)).value,
            graders.butterfly_snm(vtc(0.5), vtc(0.5)).value,
        )

    def test_malformed_curves_and_bounds_are_refused(self):
        good = vtc(0.5)
        self.assertRefused(
            graders.butterfly_snm, [(0.0, VDD)], good, detail="curve_a needs at least"
        )
        self.assertRefused(
            graders.butterfly_snm, [(0.0, VDD), (VDD, 0.0)], good, detail="curve_a needs at least"
        )
        self.assertRefused(
            graders.butterfly_snm,
            [(0.0, VDD), (0.5, VDD), (0.5, 1.0), (VDD, 0.0)],
            good,
            detail="curve_a repeats x = 0.5",
        )
        self.assertRefused(
            graders.butterfly_snm,
            good,
            [(0.0, VDD), (0.5, 1.0), (0.6, 1.2), (VDD, 0.0)],
            detail="curve_b must not rise",
        )
        self.assertRefused(
            graders.butterfly_snm, [(0.0, VDD), (0.5, math.nan), (VDD, 0.0)], good, detail="finite"
        )
        self.assertRefused(
            graders.butterfly_snm, [(0.0, VDD), (0.5, "1.0"), (VDD, 0.0)], good, detail="finite"
        )
        self.assertRefused(
            graders.butterfly_snm,
            [(0.0, VDD), (0.5,), (VDD, 0.0)],
            good,
            detail="curve_a[1] must be an (x, y) pair",
        )
        self.assertRefused(graders.butterfly_snm, good, good, min_v=math.inf, detail="min_v")
        self.assertIsInstance(graders.GraderError("x"), ValueError)


class DynamicSnmTest(GraderTestCase):
    def test_margin_is_the_largest_amplitude_whose_state_is_retained(self):
        grade = graders.dynamic_snm(DYNAMIC_SWEEP, **DYNAMIC_SETTINGS, min_v=0.3)
        self.assertEqual(grade.measurement, "dynamic_snm")
        self.assertEqual(grade.unit, "V")
        self.assertAlmostEqual(grade.value, 0.5, delta=EXACT)
        self.assertTrue(grade.passed, grade.reason)
        self.assertEqual(grade.detail["retained"], "1111110000")
        self.assertEqual(grade.detail["amplitudes_v"], AMPLITUDES)
        self.assertFalse(grade.detail["saturated"])
        self.assertEqual(grade.detail["pulse_width_s"], PULSE_WIDTH)
        self.assertEqual(grade.detail["recovery_window_s"], RECOVERY)
        self.assertEqual(grade.detail["stored_state"], 1)

    def test_dip_past_the_resolved_band_that_recovers_is_retained(self):
        grade = graders.dynamic_snm(DYNAMIC_SWEEP, **DYNAMIC_SETTINGS)
        at_end = dict(zip(grade.detail["amplitudes_v"], grade.detail["at_pulse_end_v"]))
        self.assertAlmostEqual(at_end[0.5], 0.05, delta=EXACT)
        self.assertLess(at_end[0.5], RESOLVED)
        self.assertEqual(grade.detail["retained"][5], "1")
        self.assertLess(grade.detail["excursion_v"][5], RESOLVED)
        self.assertLess(grade.detail["excursion_v"][6], 0.0)

    def test_a_denser_trace_reads_the_same(self):
        dense = []
        for item in DYNAMIC_SWEEP:
            times = [PULSE_START + (RECOVERED - PULSE_START) * i / 40 for i in range(40)] + [
                RECOVERED
            ]
            dense.append(
                graders.Disturbance(
                    item.amplitude_v, [(t, graders.value_at(item.trace, t)) for t in times]
                )
            )
        self.assertEqual(
            graders.dynamic_snm(dense, **DYNAMIC_SETTINGS).value,
            graders.dynamic_snm(DYNAMIC_SWEEP, **DYNAMIC_SETTINGS).value,
        )

    def test_planted_weak_cell_fails_its_bound(self):
        weak = [disturbance(a, critical=0.2) for a in AMPLITUDES]
        grade = graders.dynamic_snm(weak, **DYNAMIC_SETTINGS, min_v=0.3)
        self.assertAlmostEqual(grade.value, 0.1, delta=EXACT)
        self.assertFalse(grade.passed)
        self.assertIn("dynamic SNM is 0.1 V, below the minimum 0.3 V", grade.reason)

    def test_planted_cell_already_lost_fails_the_measurement(self):
        lost = [disturbance(a, critical=0.0) for a in AMPLITUDES]
        grade = graders.dynamic_snm(lost, **DYNAMIC_SETTINGS, min_v=0.3)
        self.assertIsNone(grade.value)
        self.assertFalse(grade.passed)
        self.assertIn("smallest disturbance amplitude 0 V", grade.reason)
        self.assertEqual(grade.detail["retained"], "0000000000")
        self.assertNotIn("saturated", grade.detail)

    def test_a_trace_not_in_the_stored_state_at_pulse_start_fails_the_measurement(self):
        settings = {
            "stored_state": 1,
            "pulse_start_s": 0.0,
            "pulse_width_s": 1.0,
            "recovery_window_s": 1.0,
            "resolved_v": 0.8,
        }
        trace = [(0.0, -1.2), (1.0, -1.2), (2.0, 1.2)]
        grade = graders.dynamic_snm([(0.0, trace), (0.6, trace)], **settings, min_v=0.5)
        self.assertIsNone(grade.value)
        self.assertFalse(grade.passed)
        self.assertIn("pulse start", grade.reason)
        self.assertIn("0 V", grade.reason)
        self.assertIn("0.6 V", grade.reason)
        self.assertEqual(grade.detail["uninitialised_amplitudes_v"], [0.0, 0.6])

    def test_non_monotone_retention_fails_the_measurement(self):
        patchy = [disturbance(a) for a in AMPLITUDES]
        patchy[2] = disturbance(0.2, critical=0.0)
        grade = graders.dynamic_snm(patchy, **DYNAMIC_SETTINGS)
        self.assertIsNone(grade.value)
        self.assertFalse(grade.passed)
        self.assertIn("not monotone", grade.reason)
        self.assertIn("0.2 V", grade.reason)
        self.assertIn("0.3 V", grade.reason)

    def test_a_sweep_that_never_loses_the_state_reports_a_lower_bound(self):
        tough = [disturbance(a, critical=5.0) for a in AMPLITUDES]
        grade = graders.dynamic_snm(tough, **DYNAMIC_SETTINGS, min_v=0.5)
        self.assertAlmostEqual(grade.value, 0.9, delta=EXACT)
        self.assertTrue(grade.detail["saturated"])
        self.assertTrue(grade.passed, grade.reason)

    def test_samples_are_sorted_by_amplitude(self):
        self.assertEqual(
            graders.dynamic_snm(list(reversed(DYNAMIC_SWEEP)), **DYNAMIC_SETTINGS).value,
            graders.dynamic_snm(DYNAMIC_SWEEP, **DYNAMIC_SETTINGS).value,
        )

    def test_traces_must_span_the_pulse_and_the_recovery_window(self):
        short = [disturbance(a) for a in AMPLITUDES]
        short[4] = graders.Disturbance(0.4, [(PULSE_START, SETTLED), (PULSE_END, 0.3)])
        refused = self.assertRefused(graders.dynamic_snm, short, **DYNAMIC_SETTINGS, detail="0.4 V")
        self.assertIn("4e-09 s", str(refused))
        late = [disturbance(a) for a in AMPLITUDES]
        late[0] = graders.Disturbance(0.0, [(PULSE_END, SETTLED), (RECOVERED, SETTLED)])
        self.assertRefused(graders.dynamic_snm, late, **DYNAMIC_SETTINGS, detail="span")

    def test_malformed_settings_and_samples_are_refused(self):
        for setting, value in (
            ("pulse_width_s", 0.0),
            ("recovery_window_s", -1e-9),
            ("resolved_v", 0.0),
            ("stored_state", 2),
            ("stored_state", True),
            ("pulse_start_s", math.nan),
            ("min_v", -math.inf),
        ):
            with self.subTest(setting=setting, value=value):
                self.assertRefused(
                    graders.dynamic_snm, DYNAMIC_SWEEP, **dict(DYNAMIC_SETTINGS, **{setting: value})
                )
        flat = [disturbance(a) for a in AMPLITUDES]
        flat[0] = graders.Disturbance(0.0, [(PULSE_START, SETTLED), (PULSE_START, SETTLED)])
        self.assertRefused(graders.dynamic_snm, flat, **DYNAMIC_SETTINGS, detail="repeats")
        twice = DYNAMIC_SWEEP + [disturbance(0.3)]
        self.assertRefused(graders.dynamic_snm, twice, **DYNAMIC_SETTINGS, detail="0.3 V")
        self.assertRefused(graders.dynamic_snm, [], **DYNAMIC_SETTINGS)
        self.assertRefused(graders.dynamic_snm, DYNAMIC_SWEEP + [(0.95, 1.0)], **DYNAMIC_SETTINGS)


class WriteTripMarginTest(GraderTestCase):
    def test_margin_is_the_highest_stimulus_that_still_writes(self):
        grade = graders.write_trip_margin(TRIP_SWEEP, **WRITE_SETTINGS, min_v=0.3)
        self.assertEqual(grade.measurement, "write_trip_margin")
        self.assertEqual(grade.unit, "V")
        self.assertAlmostEqual(grade.value, 0.5, delta=EXACT)
        self.assertTrue(grade.passed, grade.reason)
        self.assertAlmostEqual(grade.detail["trip_stimulus_v"], 0.5, delta=EXACT)
        self.assertEqual(grade.detail["bracket_v"], [0.5, 0.6])
        self.assertEqual(grade.detail["flips"], "1111110000")
        self.assertEqual(grade.detail["stimuli_v"], LEVELS)
        self.assertEqual(grade.detail["reference_v"], 0.0)
        self.assertEqual(grade.detail["written_state"], 0)
        self.assertTrue(grade.detail["flips_below"])
        self.assertFalse(grade.detail["saturated"])

    def test_margin_is_measured_from_the_reference_rail(self):
        raised = graders.write_trip_margin(TRIP_SWEEP, **dict(WRITE_SETTINGS, reference_v=0.2))
        self.assertAlmostEqual(raised.value, 0.3, delta=EXACT)
        self.assertEqual(raised.detail["trip_stimulus_v"], 0.5)

    def test_sweep_that_flips_above_the_trip_point_measures_down_from_its_rail(self):
        settings = {
            "written_state": 0,
            "reference_v": VDD,
            "resolved_v": RESOLVED,
            "flips_below": False,
            "min_v": 0.5,
        }
        grade = graders.write_trip_margin([wordline_write(x) for x in WORDLINE_LEVELS], **settings)
        self.assertAlmostEqual(grade.value, VDD - WORDLINE_TRIP, delta=EXACT)
        self.assertTrue(grade.passed, grade.reason)
        self.assertAlmostEqual(grade.detail["trip_stimulus_v"], WORDLINE_TRIP, delta=EXACT)
        self.assertEqual(grade.detail["bracket_v"], [1.1, 1.2])
        self.assertEqual(grade.detail["flips"], "00001111111")
        self.assertFalse(grade.detail["flips_below"])

    def test_planted_unwritable_cell_fails_the_measurement(self):
        dead = [write_attempt(x, trip=0.0) for x in LEVELS]
        grade = graders.write_trip_margin(dead, **WRITE_SETTINGS, min_v=0.3)
        self.assertIsNone(grade.value)
        self.assertFalse(grade.passed)
        self.assertIn("does not change state at any swept stimulus", grade.reason)
        self.assertNotIn("trip_stimulus_v", grade.detail)

    def test_planted_weak_driver_fails_its_bound(self):
        weak = [write_attempt(x, trip=0.25) for x in LEVELS]
        grade = graders.write_trip_margin(weak, **WRITE_SETTINGS, min_v=0.3)
        self.assertAlmostEqual(grade.value, 0.2, delta=EXACT)
        self.assertFalse(grade.passed)
        self.assertIn("write-trip margin is 0.2 V, below the minimum 0.3 V", grade.reason)

    def test_a_flip_that_reverts_is_not_a_write(self):
        reverting = [write_attempt(x) for x in LEVELS]
        reverting[5] = write_attempt(0.5, reverted=True)
        grade = graders.write_trip_margin(reverting, **WRITE_SETTINGS)
        self.assertEqual(grade.detail["flips"], "1111100000")
        self.assertAlmostEqual(grade.value, 0.4, delta=EXACT)
        all_reverting = [write_attempt(x, reverted=True) for x in LEVELS]
        lost = graders.write_trip_margin(all_reverting, **WRITE_SETTINGS)
        self.assertIsNone(lost.value)
        self.assertFalse(lost.passed)

    def test_cell_not_in_its_initial_state_fails_the_measurement(self):
        stale = [write_attempt(x) for x in LEVELS]
        stale[3] = write_attempt(0.3, before=-0.5)
        grade = graders.write_trip_margin(stale, **WRITE_SETTINGS)
        self.assertIsNone(grade.value)
        self.assertFalse(grade.passed)
        self.assertIn("initial state", grade.reason)
        self.assertIn("0.3 V", grade.reason)

    def test_non_monotone_sweep_fails_the_measurement(self):
        patchy = [write_attempt(x) for x in LEVELS]
        patchy[2] = write_attempt(0.2, trip=0.0)
        grade = graders.write_trip_margin(patchy, **WRITE_SETTINGS)
        self.assertIsNone(grade.value)
        self.assertFalse(grade.passed)
        self.assertIn("not monotone", grade.reason)

    def test_sweep_that_writes_at_every_level_reports_a_lower_bound(self):
        strong = [write_attempt(x, trip=5.0) for x in LEVELS]
        grade = graders.write_trip_margin(strong, **WRITE_SETTINGS, min_v=0.5)
        self.assertAlmostEqual(grade.value, 0.9, delta=EXACT)
        self.assertTrue(grade.detail["saturated"])
        self.assertEqual(grade.detail["bracket_v"], [0.9, None])
        self.assertTrue(grade.passed, grade.reason)

    def test_samples_are_sorted_by_stimulus(self):
        self.assertEqual(
            graders.write_trip_margin(list(reversed(TRIP_SWEEP)), **WRITE_SETTINGS).value,
            graders.write_trip_margin(TRIP_SWEEP, **WRITE_SETTINGS).value,
        )

    def test_malformed_settings_and_samples_are_refused(self):
        self.assertRefused(
            graders.write_trip_margin,
            TRIP_SWEEP,
            **dict(WRITE_SETTINGS, written_state=2),
            detail="written_state",
        )
        self.assertRefused(
            graders.write_trip_margin,
            TRIP_SWEEP,
            **dict(WRITE_SETTINGS, resolved_v=-1.0),
            detail="resolved_v",
        )
        self.assertRefused(
            graders.write_trip_margin,
            TRIP_SWEEP,
            **dict(WRITE_SETTINGS, reference_v=math.nan),
            detail="reference_v",
        )
        self.assertRefused(
            graders.write_trip_margin,
            TRIP_SWEEP,
            **dict(WRITE_SETTINGS, flips_below=1),
            detail="flips_below",
        )
        self.assertRefused(
            graders.write_trip_margin, TRIP_SWEEP, **WRITE_SETTINGS, min_v=math.nan, detail="min_v"
        )
        self.assertRefused(graders.write_trip_margin, [], **WRITE_SETTINGS)
        self.assertRefused(
            graders.write_trip_margin,
            TRIP_SWEEP + [write_attempt(0.3)],
            **WRITE_SETTINGS,
            detail="0.3 V",
        )
        broken = TRIP_SWEEP + [graders.TripSample(0.95, 1.2, math.nan, -1.2)]
        self.assertRefused(graders.write_trip_margin, broken, **WRITE_SETTINGS, detail="finite")
        self.assertRefused(
            graders.write_trip_margin, TRIP_SWEEP + [(0.95, 1.2, -1.2)], **WRITE_SETTINGS
        )


class SaDifferentialSplitTest(GraderTestCase):
    def test_signed_differential_at_the_observation_point(self):
        bl, blb = bitlines(0.7)
        grade = graders.sa_differential_split(bl, blb, stored_state=1, at_s=ns(1.5), min_v=0.3)
        self.assertEqual(grade.measurement, "sa_differential_split")
        self.assertEqual(grade.unit, "V")
        self.assertAlmostEqual(grade.value, 0.525, delta=EXACT)
        self.assertAlmostEqual(grade.detail["bl_v"], 1.775, delta=EXACT)
        self.assertAlmostEqual(grade.detail["blb_v"], 1.25, delta=EXACT)
        self.assertAlmostEqual(grade.detail["favouring_stored_state_v"], 0.525, delta=EXACT)
        self.assertAlmostEqual(grade.detail["observed_at_s"], ns(1.5), delta=TIME)
        self.assertTrue(grade.passed, grade.reason)

    def test_a_strobe_crossing_locates_the_observation_point(self):
        bl, blb = bitlines(0.7)
        grade = graders.sa_differential_split(
            bl, blb, stored_state=1, strobe=SAE, strobe_level_v=LEVEL, min_v=0.3
        )
        self.assertAlmostEqual(grade.value, 0.525, delta=EXACT)
        self.assertAlmostEqual(grade.detail["observed_at_s"], ns(1.5), delta=TIME)
        self.assertIn("rising", grade.detail["observation"])
        self.assertTrue(grade.passed, grade.reason)

    def test_the_sign_follows_the_input_order(self):
        bl, blb = bitlines(0.7)
        swapped = graders.sa_differential_split(blb, bl, stored_state=0, at_s=ns(1.5), min_v=0.3)
        self.assertAlmostEqual(swapped.value, -0.525, delta=EXACT)
        self.assertTrue(swapped.passed, swapped.reason)
        self.assertAlmostEqual(swapped.detail["favouring_stored_state_v"], 0.525, delta=EXACT)

    def test_planted_wrong_polarity_fails(self):
        bl, blb = bitlines(0.7)
        grade = graders.sa_differential_split(bl, blb, stored_state=0, at_s=ns(1.5), min_v=0.3)
        self.assertAlmostEqual(grade.value, 0.525, delta=EXACT)
        self.assertAlmostEqual(grade.detail["favouring_stored_state_v"], -0.525, delta=EXACT)
        self.assertFalse(grade.passed)
        self.assertIn(
            "the differential in favour of the stored state is -0.525 V, below the minimum 0.3 V",
            grade.reason,
        )

    def test_planted_collapsed_split_fails(self):
        bl, blb = bitlines(1.7)
        grade = graders.sa_differential_split(bl, blb, stored_state=1, at_s=ns(2.5), min_v=0.1)
        self.assertAlmostEqual(grade.value, 0.05, delta=EXACT)
        self.assertFalse(grade.passed)

    def test_the_observation_point_must_lie_inside_both_traces(self):
        bl, blb = bitlines(0.7)
        refused = self.assertRefused(
            graders.sa_differential_split, bl, blb, stored_state=1, at_s=ns(3.5)
        )
        self.assertIn("bl, blb", str(refused))
        self.assertIn("3.5e-09 s", str(refused))

    def test_the_observation_point_is_given_exactly_once(self):
        bl, blb = bitlines(0.7)
        self.assertRefused(
            graders.sa_differential_split, bl, blb, stored_state=1, detail="exactly one"
        )
        self.assertRefused(
            graders.sa_differential_split,
            bl,
            blb,
            stored_state=1,
            at_s=ns(1.5),
            strobe=SAE,
            strobe_level_v=LEVEL,
            detail="exactly one",
        )
        self.assertRefused(
            graders.sa_differential_split,
            bl,
            blb,
            stored_state=1,
            strobe=SAE,
            detail="strobe_level_v",
        )
        self.assertRefused(
            graders.sa_differential_split,
            bl,
            blb,
            stored_state=1,
            strobe=SAE,
            strobe_level_v=LEVEL,
            strobe_direction="up",
            detail="strobe_direction",
        )
        flat = [(ns(0), 0.0), (ns(3), 0.0)]
        self.assertRefused(
            graders.sa_differential_split,
            bl,
            blb,
            stored_state=1,
            strobe=flat,
            strobe_level_v=LEVEL,
            detail="no rising crossing",
        )

    def test_malformed_settings_are_refused(self):
        bl, blb = bitlines(0.7)
        self.assertRefused(
            graders.sa_differential_split,
            bl,
            blb,
            stored_state=2,
            at_s=ns(1.5),
            detail="stored_state",
        )
        self.assertRefused(
            graders.sa_differential_split, bl, blb, stored_state=1, at_s=math.nan, detail="at_s"
        )
        self.assertRefused(
            graders.sa_differential_split,
            bl,
            blb,
            stored_state=1,
            at_s=ns(1.5),
            min_v=math.inf,
            detail="min_v",
        )
        self.assertRefused(
            graders.sa_differential_split,
            bl,
            [(ns(0), VDD), (ns(0), 0.7)],
            stored_state=1,
            at_s=ns(1.5),
            detail="blb repeats",
        )


class SaOffsetTest(GraderTestCase):
    def test_offset_is_the_input_where_the_output_differential_crosses_zero(self):
        grade = graders.sa_offset(offset_sweep(0.004), resolve_v=0.5, max_abs_v=0.01)
        self.assertEqual(grade.measurement, "sa_offset")
        self.assertEqual(grade.unit, "V")
        self.assertAlmostEqual(grade.value, 0.004, delta=EXACT)
        self.assertTrue(grade.passed, grade.reason)
        self.assertEqual(grade.detail["decisions"], "0000?11")
        self.assertEqual(grade.detail["bracket_v"], [0.0, 0.01])

    def test_unresolved_samples_inside_the_bracket_are_not_skipped(self):
        samples = [(-0.020, -1.2), (0.008, 0.0), (0.020, 1.2)]
        grade = graders.sa_offset(samples, resolve_v=0.5, max_abs_v=0.005)
        self.assertAlmostEqual(grade.value, 0.008, delta=EXACT)
        self.assertFalse(grade.passed)

    def test_a_non_monotone_output_inside_the_bracket_fails_the_measurement(self):
        samples = [(-0.020, -1.2), (-0.001, -0.05), (0.000, 0.02), (0.009, -0.03), (0.020, 1.2)]
        grade = graders.sa_offset(samples, resolve_v=0.5, max_abs_v=0.005)
        self.assertIsNone(grade.value)
        self.assertFalse(grade.passed)
        self.assertIn("changes sign 3 times", grade.reason)
        self.assertEqual(grade.detail["decisions"], "0???1")
        self.assertNotIn("crossing_segment_v", grade.detail)

    def test_a_negative_offset_keeps_its_sign(self):
        grade = graders.sa_offset(offset_sweep(-0.006), resolve_v=0.5, max_abs_v=0.01)
        self.assertAlmostEqual(grade.value, -0.006, delta=EXACT)
        self.assertEqual(grade.detail["decisions"], "00?1111")
        self.assertTrue(grade.passed, grade.reason)

    def test_planted_offset_beyond_the_sweep_fails_the_measurement(self):
        grade = graders.sa_offset(offset_sweep(0.025), resolve_v=0.5, max_abs_v=0.01)
        self.assertIsNone(grade.value)
        self.assertFalse(grade.passed)
        self.assertIn("never change from 0 to 1", grade.reason)
        self.assertIn("-0.02 V .. 0.02 V", grade.reason)
        self.assertNotIn("bracket_v", grade.detail)

    def test_planted_offset_inside_the_sweep_fails_its_bound(self):
        grade = graders.sa_offset(offset_sweep(0.012), resolve_v=0.5, max_abs_v=0.01)
        self.assertAlmostEqual(grade.value, 0.012, delta=EXACT)
        self.assertFalse(grade.passed)
        self.assertIn("offset magnitude is 0.012 V, above the maximum 0.01 V", grade.reason)

    def test_saturated_bracketing_samples_give_the_bracket_midpoint(self):
        grade = graders.sa_offset(offset_sweep(0.004, gain=1e4), resolve_v=0.5, max_abs_v=0.01)
        self.assertEqual(grade.detail["decisions"], "0000111")
        self.assertAlmostEqual(grade.value, 0.0025, delta=EXACT)

    def test_non_monotone_decisions_fail_the_measurement(self):
        patchy = offset_sweep(0.004)
        patchy[2] = (-0.005, 1.2)
        grade = graders.sa_offset(patchy, resolve_v=0.5)
        self.assertIsNone(grade.value)
        self.assertFalse(grade.passed)
        self.assertIn("not monotone", grade.reason)

    def test_an_unresolved_sample_outside_the_bracket_fails_the_measurement(self):
        lazy = offset_sweep(0.004)
        lazy[6] = (0.02, 0.0)
        grade = graders.sa_offset(lazy, resolve_v=0.5)
        self.assertIsNone(grade.value)
        self.assertFalse(grade.passed)
        self.assertIn("not monotone", grade.reason)
        self.assertIn("0000?1?", grade.reason)

    def test_samples_are_sorted_by_input(self):
        self.assertEqual(
            graders.sa_offset(list(reversed(offset_sweep(0.004))), resolve_v=0.5).value,
            graders.sa_offset(offset_sweep(0.004), resolve_v=0.5).value,
        )

    def test_malformed_settings_and_samples_are_refused(self):
        self.assertRefused(
            graders.sa_offset, offset_sweep(0.004), resolve_v=0.0, detail="resolve_v"
        )
        self.assertRefused(
            graders.sa_offset,
            offset_sweep(0.004),
            resolve_v=0.5,
            max_abs_v=-math.inf,
            detail="max_abs_v",
        )
        self.assertRefused(graders.sa_offset, [], resolve_v=0.5)
        self.assertRefused(
            graders.sa_offset,
            offset_sweep(0.004) + [(0.0, 1.0)],
            resolve_v=0.5,
            detail="repeats x = 0",
        )
        self.assertRefused(
            graders.sa_offset,
            offset_sweep(0.004) + [(0.03, math.inf)],
            resolve_v=0.5,
            detail="finite",
        )


class ReadTimingTest(GraderTestCase):
    def test_delay_is_from_the_clock_crossing_to_the_output_crossing(self):
        grade = graders.read_timing(CLOCK, DOUT_RISE, **TIMING, **READ, max_s=ns(0.6))
        self.assertEqual(grade.measurement, "t_clk_to_q")
        self.assertEqual(grade.unit, "s")
        self.assertAlmostEqual(grade.value, ns(0.43), delta=TIME)
        self.assertTrue(grade.passed, grade.reason)
        self.assertAlmostEqual(grade.detail["clock_crossing_s"], ns(1.02), delta=TIME)
        self.assertAlmostEqual(grade.detail["response_crossing_s"], ns(1.45), delta=TIME)
        self.assertEqual(grade.detail["clock_signal"], "CLK")
        self.assertEqual(grade.detail["response_signal"], "DOUT")
        self.assertEqual(grade.detail["response_direction"], "rising")
        self.assertEqual(grade.detail["window_s"], [WINDOW[0], WINDOW[1]])

    def test_a_falling_output_is_timed_by_its_own_crossing(self):
        grade = graders.read_timing(
            CLOCK, DOUT_FALL, **TIMING, response_level_v=LEVEL, response_direction="falling"
        )
        self.assertAlmostEqual(grade.value, ns(0.43), delta=TIME)
        self.assertTrue(grade.passed, grade.reason)
        self.assertAlmostEqual(grade.detail["response_crossing_s"], ns(1.45), delta=TIME)

    def test_planted_missing_response_fails_the_measurement(self):
        grade = graders.read_timing(CLOCK, wave([(0, 0)]), **TIMING, **READ, max_s=ns(0.6))
        self.assertIsNone(grade.value)
        self.assertFalse(grade.passed)
        self.assertIn(
            "no DOUT rising crossing at 0.9 V after the CLK rising crossing at 1.02e-09 s "
            "within the operation window",
            grade.reason,
        )
        self.assertIn("missing", grade.reason)
        self.assertNotIn("response_crossing_s", grade.detail)
        self.assertAlmostEqual(grade.detail["clock_crossing_s"], ns(1.02), delta=TIME)

    def test_response_already_at_its_target_level_fails_the_measurement(self):
        grade = graders.read_timing(CLOCK, wave([(0, VDD)]), **TIMING, **READ)
        self.assertIsNone(grade.value)
        self.assertFalse(grade.passed)
        self.assertIn(
            "DOUT is already at 1.8 V, at or above the 0.9 V crossing level, when CLK crosses "
            "at 1.02e-09 s: there is no rising transition in this operation to time",
            grade.reason,
        )

    def test_a_response_ahead_of_the_clock_edge_is_not_this_operations(self):
        early = wave([(0, 0), (0.8, 0), (0.9, VDD)])
        grade = graders.read_timing(CLOCK, early, **TIMING, **READ)
        self.assertIsNone(grade.value)
        self.assertFalse(grade.passed)
        self.assertIn("already at", grade.reason)

    def test_a_response_after_the_operation_window_is_missing(self):
        late = wave([(0, 0), (9.6, 0), (9.7, VDD)])
        grade = graders.read_timing(CLOCK, late, **TIMING, **READ)
        self.assertIsNone(grade.value)
        self.assertFalse(grade.passed)
        self.assertIn("no DOUT rising crossing", grade.reason)

    def test_planted_slow_output_fails_its_bound(self):
        grade = graders.read_timing(CLOCK, SLOW_DOUT, **TIMING, **READ, max_s=ns(1.0))
        self.assertAlmostEqual(grade.value, ns(1.18), delta=TIME)
        self.assertFalse(grade.passed)
        self.assertIn("delay is 1.18e-09 s, above the maximum 1e-09 s", grade.reason)

    def test_a_glitch_before_the_read_response_fails_the_measurement(self):
        grade = graders.read_timing(CLOCK, GLITCHING_RESPONSE, **TIMING, **READ, max_s=ns(1.0))
        self.assertIsNone(grade.value)
        self.assertFalse(grade.passed)
        self.assertIn("DOUT crosses 0.9 V 3 times", grade.reason)
        self.assertIn("1.075e-09 s, 1.125e-09 s, 2.2e-09 s", grade.reason)
        self.assertNotIn("response_crossing_s", grade.detail)
        times = grade.detail["response_crossings_s"]
        self.assertEqual(len(times), 3)
        for actual, expected in zip(times, (1.075, 1.125, 2.2), strict=True):
            self.assertAlmostEqual(actual, ns(expected), delta=TIME)

    def test_a_falling_glitch_that_only_reaches_the_level_fails(self):
        glitch = wave([(0, VDD), (1.05, VDD), (1.10, LEVEL), (1.15, VDD)])
        grade = graders.read_timing(
            CLOCK, glitch, **TIMING, response_level_v=LEVEL, response_direction="falling"
        )
        self.assertIsNone(grade.value)
        self.assertFalse(grade.passed)
        self.assertIn("DOUT crosses 0.9 V 2 times", grade.reason)

    def test_the_response_can_stay_at_the_level_and_reset_after_the_window(self):
        response = wave([(0, 0), (1.35, 0), (1.55, VDD), (2.0, LEVEL), (9.6, LEVEL), (9.7, 0)])
        grade = graders.read_timing(CLOCK, response, **TIMING, **READ)
        self.assertAlmostEqual(grade.value, ns(0.43), delta=TIME)
        self.assertTrue(grade.passed, grade.reason)

    def test_the_window_must_hold_exactly_one_active_clock_edge(self):
        quiet = wave([(0, 0)])
        refused = self.assertRefused(graders.read_timing, quiet, DOUT_RISE, **TIMING, **READ)
        self.assertIn("no CLK rising crossing at 0.9 V within the operation window", str(refused))
        busy = wave([(0, 0), (1.0, 0), (1.04, VDD), (3.0, VDD), (3.04, 0), (5.0, 0), (5.04, VDD)])
        self.assertRefused(
            graders.read_timing, busy, DOUT_RISE, **TIMING, **READ, detail="2 CLK rising crossings"
        )

    def test_both_traces_must_span_the_operation_window(self):
        short = wave([(0, 0), (1.35, 0), (1.55, VDD)], stop=9.0)
        refused = self.assertRefused(
            graders.read_timing, CLOCK, short, **TIMING, **READ, detail="DOUT trace"
        )
        self.assertIn("9.5e-09 s", str(refused))

    def test_a_denser_waveform_reads_the_same(self):
        dense = [
            (ns(10) * i / 500, graders.value_at(DOUT_RISE, ns(10) * i / 500)) for i in range(500)
        ]
        dense.append(DOUT_RISE[-1])
        self.assertAlmostEqual(
            graders.read_timing(CLOCK, dense, **TIMING, **READ).value,
            graders.read_timing(CLOCK, DOUT_RISE, **TIMING, **READ).value,
            delta=TIME,
        )

    def test_malformed_settings_and_traces_are_refused(self):
        reversed_window = dict(TIMING, window=(ns(9.5), ns(0.5)))
        self.assertRefused(
            graders.read_timing, CLOCK, DOUT_RISE, **reversed_window, **READ, detail="window"
        )
        bad_level = dict(TIMING, clock_level_v=math.nan)
        self.assertRefused(
            graders.read_timing, CLOCK, DOUT_RISE, **bad_level, **READ, detail="clock_level_v"
        )
        self.assertRefused(
            graders.read_timing,
            CLOCK,
            DOUT_RISE,
            **TIMING,
            **dict(READ, response_direction="up"),
            detail="response_direction",
        )
        self.assertRefused(
            graders.read_timing, CLOCK, DOUT_RISE, **TIMING, **READ, max_s=math.nan, detail="max_s"
        )
        self.assertRefused(
            graders.read_timing,
            CLOCK,
            DOUT_RISE,
            **TIMING,
            **dict(READ, response_signal=""),
            detail="response_signal",
        )
        duplicated = [(ns(0), 0), (ns(1), 0), (ns(1), 0), (ns(10), 0)]
        self.assertRefused(
            graders.read_timing, CLOCK, duplicated, **TIMING, **READ, detail="DOUT trace repeats"
        )


class WriteTimingTest(GraderTestCase):
    def test_delay_is_from_the_clock_crossing_to_the_completion_crossing(self):
        grade = graders.write_timing(
            CLOCK, WDONE, **TIMING, response_signal="WDONE", **READ, max_s=ns(1.5)
        )
        self.assertEqual(grade.measurement, "t_clk_to_write_complete")
        self.assertEqual(grade.unit, "s")
        self.assertAlmostEqual(grade.value, ns(1.28), delta=TIME)
        self.assertTrue(grade.passed, grade.reason)
        self.assertAlmostEqual(grade.detail["response_crossing_s"], ns(2.3), delta=TIME)
        self.assertEqual(grade.detail["response_signal"], "WDONE")

    def test_planted_write_that_never_completes_fails_the_measurement(self):
        grade = graders.write_timing(
            CLOCK, wave([(0, 0)]), **TIMING, response_signal="WDONE", **READ
        )
        self.assertIsNone(grade.value)
        self.assertFalse(grade.passed)
        self.assertIn("no WDONE rising crossing", grade.reason)
        self.assertIn("missing", grade.reason)

    def test_planted_slow_write_fails_its_bound(self):
        grade = graders.write_timing(
            CLOCK, WDONE, **TIMING, response_signal="WDONE", **READ, max_s=ns(1.0)
        )
        self.assertAlmostEqual(grade.value, ns(1.28), delta=TIME)
        self.assertFalse(grade.passed)

    def test_a_glitch_before_write_completion_fails_the_measurement(self):
        grade = graders.write_timing(
            CLOCK, GLITCHING_RESPONSE, **TIMING, response_signal="WDONE", **READ, max_s=ns(1.0)
        )
        self.assertIsNone(grade.value)
        self.assertFalse(grade.passed)
        self.assertIn("WDONE crosses 0.9 V 3 times", grade.reason)
        self.assertIn("1.075e-09 s, 1.125e-09 s, 2.2e-09 s", grade.reason)


class BoundContractTest(GraderTestCase):
    """Changing a supplied bound on an unchanged valid fixture changes the
    verdict without changing the measured value."""

    CASES: ClassVar[list] = [
        (
            "butterfly SNM",
            "min",
            0.3,
            0.7,
            lambda bound: graders.butterfly_snm(vtc(0.5), vtc(0.5), min_v=bound),
        ),
        (
            "dynamic SNM",
            "min",
            0.3,
            0.7,
            lambda bound: graders.dynamic_snm(DYNAMIC_SWEEP, **DYNAMIC_SETTINGS, min_v=bound),
        ),
        (
            "write-trip margin",
            "min",
            0.3,
            0.7,
            lambda bound: graders.write_trip_margin(TRIP_SWEEP, **WRITE_SETTINGS, min_v=bound),
        ),
        (
            "sense-amp split",
            "min",
            0.3,
            0.7,
            lambda bound: graders.sa_differential_split(
                *bitlines(0.7), stored_state=1, at_s=ns(1.5), min_v=bound
            ),
        ),
        (
            "sense-amp offset",
            "max_abs",
            0.01,
            0.002,
            lambda bound: graders.sa_offset(offset_sweep(0.004), resolve_v=0.5, max_abs_v=bound),
        ),
        (
            "read timing",
            "max",
            ns(0.6),
            ns(0.2),
            lambda bound: graders.read_timing(CLOCK, DOUT_RISE, **TIMING, **READ, max_s=bound),
        ),
        (
            "write timing",
            "max",
            ns(1.5),
            ns(1.0),
            lambda bound: graders.write_timing(
                CLOCK, WDONE, **TIMING, response_signal="WDONE", **READ, max_s=bound
            ),
        ),
    ]

    def test_a_tighter_bound_flips_the_verdict_and_keeps_the_value(self):
        for name, kind, loose, tight, grade_with in self.CASES:
            with self.subTest(measurement=name):
                passing, failing = grade_with(loose), grade_with(tight)
                self.assertIsNotNone(passing.value)
                self.assertTrue(passing.passed, passing.reason)
                self.assertEqual(passing.bound, graders.Bound(kind, loose))
                self.assertEqual(failing.value, passing.value)
                self.assertFalse(failing.passed)
                self.assertEqual(failing.bound, graders.Bound(kind, tight))
                self.assertIn(
                    f"{_num(tight)} s" if kind == "max" else f"{_num(tight)} V", failing.reason
                )
                self.assertIn(
                    "above the maximum" if kind != "min" else "below the minimum", failing.reason
                )

    def test_without_a_bound_a_measurement_passes_on_its_own(self):
        for name, _, _, _, grade_with in self.CASES:
            with self.subTest(measurement=name):
                grade = grade_with(None)
                self.assertIsNone(grade.bound)
                self.assertTrue(grade.passed, grade.reason)
                self.assertEqual(grade.reason, "")
                self.assertEqual(grade.value, grade_with(0).value)

    def test_a_failed_measurement_fails_whatever_the_bound(self):
        planted = [
            lambda bound: graders.butterfly_snm(DEAD_CELL, DEAD_CELL, min_v=bound),
            lambda bound: graders.dynamic_snm(
                [disturbance(a, critical=0.0) for a in AMPLITUDES], **DYNAMIC_SETTINGS, min_v=bound
            ),
            lambda bound: graders.write_trip_margin(
                [write_attempt(x, trip=0.0) for x in LEVELS], **WRITE_SETTINGS, min_v=bound
            ),
            lambda bound: graders.sa_offset(offset_sweep(0.025), resolve_v=0.5, max_abs_v=bound),
            lambda bound: graders.read_timing(CLOCK, wave([(0, 0)]), **TIMING, **READ, max_s=bound),
            lambda bound: graders.write_timing(
                CLOCK, wave([(0, 0)]), **TIMING, response_signal="WDONE", **READ, max_s=bound
            ),
        ]
        for index, grade_with in enumerate(planted):
            for bound in (None, 0.0, 1.0):
                with self.subTest(fixture=index, bound=bound):
                    grade = grade_with(bound)
                    self.assertIsNone(grade.value)
                    self.assertFalse(grade.passed)
                    self.assertTrue(grade.reason)


class CrossingHelpersTest(GraderTestCase):
    def test_crossings_are_interpolated_and_kept_to_their_direction(self):
        trace = [(0.0, 0.0), (1e-9, 0.0), (1.04e-9, VDD), (2e-9, VDD), (2.5e-9, 0.0)]
        rising = graders.crossings(trace, LEVEL, "rising")
        falling = graders.crossings(trace, LEVEL, "falling")
        self.assertEqual(len(rising), 1)
        self.assertAlmostEqual(rising[0], 1.02e-9, delta=TIME)
        self.assertEqual(len(falling), 1)
        self.assertAlmostEqual(falling[0], 2.25e-9, delta=TIME)

    def test_a_sample_exactly_at_the_level_belongs_to_the_crossing_arriving_at_it(self):
        trace = [(0.0, 0.0), (1e-9, LEVEL), (2e-9, VDD)]
        self.assertEqual(graders.crossings(trace, LEVEL, "rising"), [1e-9])
        self.assertEqual(graders.crossings(trace, LEVEL, "falling"), [])

    def test_the_search_window_is_half_open(self):
        trace = [(0.0, 0.0), (1e-9, VDD), (2e-9, 0.0)]
        half = 0.5e-9
        self.assertEqual(graders.crossings(trace, LEVEL, "rising", half, 0.6e-9), [half])
        self.assertEqual(graders.crossings(trace, LEVEL, "rising", 0.0, half), [])
        self.assertEqual(graders.crossings(trace, LEVEL, "rising", 0.6e-9, 2e-9), [])

    def test_value_at_interpolates_and_refuses_to_extrapolate(self):
        trace = [(0.0, 0.0), (2e-9, VDD)]
        self.assertAlmostEqual(graders.value_at(trace, 0.5e-9), 0.45, delta=EXACT)
        self.assertEqual(graders.value_at(trace, 2e-9), VDD)
        refused = self.assertRefused(graders.value_at, trace, 2.1e-9)
        self.assertIn("2.1e-09 s", str(refused))
        self.assertRefused(graders.value_at, trace, -1e-9)


def _num(x: float) -> str:
    return f"{x:.6g}"


if __name__ == "__main__":
    unittest.main()
