"""Hermetic checks of the full-macro smoke: stimulus, grader and verdict (no SPICE)."""

import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest

SIM = Path(__file__).resolve().parent
sys.path.insert(0, str(SIM))
sys.path.insert(0, str(SIM / "macro"))

import macro_bench as bench  # noqa: E402

# Loaded under its own name: other experiments also have a run.py.
_spec = importlib.util.spec_from_file_location("macro_run", SIM / "macro" / "run.py")
run = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(run)

VDD = 1.8
GOOD = {4: 0xDEADBEEF, 5: 0xCA34BA78}
SWAPPED = {4: 0xDEADBEEF, 5: 0xCA3456BE}


def waves(words, level=lambda bit: bit * VDD, stop_ns=bench.STOP_NS, start=bench.initial_word):
    """DOUT takes each read's word 2.5 ns after its clock edge and holds it.

    The 64 saved storage nodes hold `start(address)` throughout.
    """
    step = 0.05
    times = [i * step * bench.NS for i in range(round(stop_ns / step) + 1)]
    out = {name: [0.0] * len(times) for name in bench.SIGNALS}
    for address in (bench.A, bench.B):
        for b in range(bench.BITS):
            out[bench.cell_node(address, b)] = [(start(address) >> b & 1) * VDD] * len(times)
    for i, t in enumerate(times):
        word = None
        for cycle in sorted(words):
            if t / bench.NS >= bench.PERIOD_NS * cycle + bench.CLK_RISE_NS + 2.5:
                word = words[cycle]
        for b in range(bench.BITS):
            out[f"dout{b}"][i] = 0.9 if word is None else level(word >> b & 1)
    return times, out


def write_waves(path, times, columns):
    with path.open("w") as dest:
        dest.write(" ".join(["time", *[f"v({s})" for s in bench.SIGNALS]]) + "\n")
        for i, t in enumerate(times):
            dest.write(" ".join(f"{x:.7e}" for x in [t, *[columns[s][i] for s in bench.SIGNALS]]) + "\n")


def case(kind, words):
    times, columns = waves(words)
    return {"id": f"{kind}_{bench.POINT}", "kind": kind, **bench.grade(times, columns, VDD)}


class StimulusTests(unittest.TestCase):
    def test_expected_words_are_the_example_checked_against_the_verilog_model(self):
        self.assertEqual({c: w for c, _, w in bench.expected_reads()}, GOOD)
        self.assertEqual({c: w for c, _, w in bench.expected_reads((0, 1))}, SWAPPED)

    def test_the_two_addresses_differ_in_the_column_bit_and_a_row_bit(self):
        self.assertTrue((bench.A ^ bench.B) & 0x80)
        self.assertTrue((bench.A ^ bench.B) & 0x7F)

    def test_the_masked_write_differs_from_the_stored_word_in_every_byte(self):
        writes = [(a, din, mask) for kind, a, din, mask in bench.OPS if kind == "write"]
        (_, first, _), (address, new, mask) = writes[1], writes[2]
        self.assertEqual((address, mask), (bench.B, 0b0101))
        for k in range(4):
            self.assertNotEqual(first >> 8 * k & 0xFF, new >> 8 * k & 0xFF)

    def test_every_written_bit_starts_as_the_complement_of_its_first_write(self):
        self.assertEqual(bench.initial_word(bench.A), 0xDEADBEEF ^ 0xFFFFFFFF)
        self.assertEqual(bench.initial_word(bench.B), 0xCAFEBABE ^ 0xFFFFFFFF)

    def test_a_read_presents_the_complement_of_its_word_with_every_mask_bit_set(self):
        for cycle, _, word in bench.expected_reads():
            kind, _, din, mask = bench.OPS[cycle]
            self.assertEqual((kind, din, mask), ("read", word ^ 0xFFFFFFFF, 0b1111))

    def test_inputs_settle_before_the_clock_edge_that_samples_them(self):
        source = bench.pwl([0, 1, 1, 0], VDD)
        self.assertEqual(source, "PWL(0 0 7n 0 7.47n 1.8 27n 1.8 27.47n 0)")
        self.assertLess(bench.INPUT_MOVE_NS + bench.RAMP_NS, bench.PERIOD_NS + bench.CLK_RISE_NS)

    def test_the_starting_contents_hold_both_nodes_of_all_8192_cells(self):
        lines = bench.initial_state()
        switches = [line.split() for line in lines if line.startswith("S")]
        self.assertEqual(len(switches), 2 * 8192)
        self.assertEqual(len({line[1] for line in switches}), 2 * 8192)
        self.assertFalse(any(line.startswith(".ic") for line in lines))
        # Address 0x11 bit 0 sits in column 0, row 17 and starts as ~0xCAFEBABE bit 0 = 1.
        self.assertIn("Sq_0_17 xmacro.xcol_0.q_17 vdd init 0 init_sw", lines)
        self.assertIn("Sqb_0_17 xmacro.xcol_0.qb_17 0 init 0 init_sw", lines)
        # Address 0xA7 bit 0 sits in column 1, row 39 and starts as ~0xDEADBEEF bit 0 = 0.
        self.assertIn("Sq_1_39 xmacro.xcol_1.q_39 0 init 0 init_sw", lines)
        self.assertIn("Sqb_1_39 xmacro.xcol_1.qb_39 vdd init 0 init_sw", lines)

    def test_the_switches_open_before_the_first_clock_edge_and_the_check(self):
        self.assertLess(bench.INIT_RELEASE_NS, bench.INIT_CHECK_NS)
        self.assertLess(bench.INIT_CHECK_NS, bench.CLK_RISE_NS)
        self.assertIn(f"{bench.INIT_RELEASE_NS:g}n 0)", bench.initial_state()[1])

    def test_the_saved_storage_nodes_are_the_cells_the_trace_reaches(self):
        sys.path.insert(0, str(SIM.parent / "design/macro"))
        import trace
        _, reached = trace.trace((SIM.parent / "design/macro/sram_256x32.spice").read_text())
        for address in (bench.A, bench.B):
            for b in range(bench.BITS):
                cell = reached[address, b].replace(".xcell_", ".q_")
                self.assertEqual(bench.cell_node(address, b), f"{bench.INSTANCE}.{cell}")

    def test_the_planted_fault_rewires_only_the_sixteen_mask_pins(self):
        netlist = (SIM.parent / "design/macro/sram_256x32.spice").read_text()
        faulty = bench.plant_mask_swap(netlist)
        changed = [(a, b) for a, b in zip(netlist.splitlines(), faulty.splitlines(), strict=True) if a != b]
        self.assertEqual(len(changed), 16)
        self.assertIn(("Xwrite_0 wr wmask_q_0 din_q_0 io_0 iob_0 VDD VSS write_driver",
                       "Xwrite_0 wr wmask_q_1 din_q_0 io_0 iob_0 VDD VSS write_driver"), changed)
        with self.assertRaisesRegex(ValueError, "cannot find"):
            bench.plant_mask_swap(faulty.replace("Xwrite_3 ", "Xw_3 "))

    def test_the_deck_connects_the_macro_in_its_own_port_order(self):
        netlist = (SIM.parent / "design/macro/sram_256x32.spice").read_text()
        ports = bench.top_ports(netlist)
        self.assertEqual(len(ports), 81)
        point, models = run.point(), type("Models", (), {"variant": "sky130A", "model_lib_rel": "lib.spice"})
        deck = bench.deck(point, models, ports)
        card = deck[deck.index("xmacro clk"):].split("sram_256x32")[0].replace("\n+", "").split()
        self.assertEqual(card[1:], [{"vdd": "vdd", "vss": "0"}.get(n, n) for n in map(bench.deck_net, ports)])
        self.assertIn(f"tran 50p {bench.STOP_NS:g}n", deck)
        with self.assertRaisesRegex(ValueError, "differ from the bench pins"):
            bench.deck(point, models, ports[:-3] + ["EXTRA", "VDD", "VSS"])


class GraderTests(unittest.TestCase):
    def test_the_expected_words_pass_with_the_stated_sampling_time(self):
        result = bench.grade(*waves(GOOD), VDD)
        self.assertTrue(result["pass"], result["failures"])
        self.assertEqual([(r["address"], r["observed"]) for r in result["reads"]],
                         [("A7", "DEADBEEF"), ("11", "CA34BA78")])
        self.assertAlmostEqual(result["reads"][0]["sample_ns"], 40 + 1.0 + 0.235 + 5.0)

    def test_the_starting_contents_are_reported_and_graded(self):
        result = bench.grade(*waves(GOOD), VDD)
        self.assertEqual([(w["address"], w["observed"]) for w in result["initial"]],
                         [("A7", "21524110"), ("11", "35014541")])
        already = bench.grade(*waves(GOOD, start=lambda address: 0xDEADBEEF), VDD)
        self.assertFalse(already["pass"])
        self.assertEqual({f["check"] for f in already["failures"]}, {"initial_state"})
        self.assertFalse(bench.fault_detected(already))

    def test_a_fault_run_with_wrong_starting_contents_is_not_a_detection(self):
        result = bench.grade(*waves(SWAPPED, start=lambda address: 0), VDD)
        self.assertFalse(bench.fault_detected(result))

    def test_one_wrong_bit_fails_naming_the_cycle_and_bit(self):
        result = bench.grade(*waves({4: 0xDEADBEEF ^ 1 << 13, 5: 0xCA34BA78}), VDD)
        self.assertEqual([(f["check"], f["cycle"], f["bit"], f["expected"], f["observed"])
                          for f in result["failures"]], [("read_data", 4, 13, 1, 0)])

    def test_a_level_between_the_thresholds_is_invalid_and_fails(self):
        result = bench.grade(*waves(GOOD, level=lambda bit: 0.85 * VDD if bit else 0.0), VDD)
        self.assertFalse(result["pass"])
        self.assertTrue(all(f["observed"] is None for f in result["failures"]))
        self.assertEqual({f["check"] for f in result["failures"]}, {"read_data"})
        self.assertEqual(result["reads"][0]["observed"], "xxxxxxxx")

    def test_a_word_that_arrives_after_the_sampling_time_fails(self):
        times, columns = waves({4: 0xDEADBEEF})  # the second read never appears
        self.assertFalse(bench.grade(times, columns, VDD)["pass"])

    def test_the_planted_fault_is_detected_only_as_the_bits_it_must_change(self):
        faulty = bench.grade(*waves(SWAPPED), VDD)
        self.assertFalse(faulty["pass"])
        self.assertTrue(bench.fault_detected(faulty))
        self.assertEqual({f["bit"] // 8 for f in faulty["failures"]}, {0, 1})
        self.assertEqual({f["cycle"] for f in faulty["failures"]}, {5})
        self.assertFalse(bench.fault_detected(bench.grade(*waves(GOOD), VDD)))
        self.assertFalse(bench.fault_detected(bench.grade(*waves({4: 0, 5: 0}), VDD)))

    def test_traces_that_stop_early_cannot_be_graded(self):
        times, columns = waves(GOOD, stop_ns=45.0)
        with self.assertRaisesRegex(ValueError, "no samples around 46.235"):
            bench.grade(times, columns, VDD)


class WaveFileTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "waves.dat"

    def test_a_complete_file_round_trips(self):
        times, columns = waves(GOOD)
        write_waves(self.path, times, columns)
        self.assertTrue(bench.grade(*bench.read_waves(self.path), VDD)["pass"])

    def test_an_incomplete_transient_is_refused(self):
        write_waves(self.path, *waves(GOOD, stop_ns=58.0))
        with self.assertRaisesRegex(ValueError, "incomplete"):
            bench.read_waves(self.path)

    def test_a_missing_column_is_refused(self):
        times, columns = waves(GOOD)
        write_waves(self.path, times, columns)
        text = self.path.read_text().replace("v(dout7) ", "", 1)
        self.path.write_text(text)
        with self.assertRaisesRegex(ValueError, "unexpected waveform columns"):
            bench.read_waves(self.path)

    def test_a_truncated_row_is_refused(self):
        times, columns = waves(GOOD)
        write_waves(self.path, times, columns)
        self.path.write_text(self.path.read_text().rsplit(" ", 3)[0] + "\n")
        with self.assertRaisesRegex(ValueError, "ragged"):
            bench.read_waves(self.path)


class VerdictTests(unittest.TestCase):
    def test_a_passing_smoke_with_its_detected_fault_has_no_problems(self):
        self.assertEqual(run.verdict([case("smoke", GOOD), case(bench.MASK_SWAP, SWAPPED)]), [])

    def test_a_failing_smoke_is_a_problem(self):
        problems = run.verdict([case("smoke", SWAPPED), case(bench.MASK_SWAP, SWAPPED)])
        self.assertEqual(len(problems), 1)
        self.assertIn("smoke", problems[0])

    def test_an_undetected_fault_is_a_problem(self):
        problems = run.verdict([case("smoke", GOOD), case(bench.MASK_SWAP, GOOD)])
        self.assertEqual(len(problems), 1)
        self.assertIn("not detected", problems[0])

    def test_a_fault_run_that_fails_other_bits_is_not_a_detection(self):
        problems = run.verdict([case("smoke", GOOD), case(bench.MASK_SWAP, {4: 0, 5: 0xCA3456BE})])
        self.assertIn("not detected", problems[0])

    def test_a_missing_deck_or_waveform_is_a_problem(self):
        self.assertTrue(run.verdict([case("smoke", GOOD)]))
        self.assertEqual(run.verdict([case("smoke", GOOD)], require_both=False), [])
        broken = {"id": "x", "kind": bench.MASK_SWAP, "error": "waves.dat: empty", "pass": False}
        self.assertIn("x: waves.dat: empty", run.verdict([case("smoke", GOOD), broken]))

    def test_grading_a_run_directory_without_waveforms_reports_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            (work / "cases.json").write_text('[{"id": "smoke_tt_25c_1.80v", "kind": "smoke", "vdd": 1.8}]')
            results = run.grade_run(work)
        self.assertIn("error", results[0])
        self.assertTrue(run.verdict(results, require_both=False))

    def test_the_record_states_sampling_thresholds_identities_and_both_results(self):
        results = []
        for kind, words in (("smoke", GOOD), (bench.MASK_SWAP, SWAPPED)):
            results.append({**case(kind, words), "point": bench.POINT, "deck_sha256": "d" * 64,
                            "netlist": run.NETLISTS[kind], "netlist_sha256": "e" * 64})
        results[0].update(waves_sha256="f" * 64, duration_s=962.2)
        source = {"git": {"commit": "1" * 40, "dirty": False}, "pdk": "fixture PDK", "python": "3.12",
                  "grader_git": {"commit": "2" * 40, "dirty": False}}
        environment = {"engine_version": "47", "klt_version": "0.0", "threads_per_worker": 1,
                       "ngspice_init": {"source": "request", "lines": ["option klu", "option noinit"]},
                       "remote": {"job_id": "klt-sim-fixture", "instance_type": "fixture.large",
                                  "client_klt_version": "9.9",
                                  "worker_environment": {"pdk": {"stamp_text": "worker PDK"}}}}
        self.assertIn("none (local run)", run.render(results, source, {"engine_version": "47"}))
        text = run.render(results, source, environment)
        for wanted in ("f" * 64, "2" * 40, "worker PDK", "`klt-sim-fixture` on fixture.large",
                       "klt 9.9 submitted them", "smoke 962 s", "1 thread(s) per deck",
                       "init `option klu; option noinit`"):
            self.assertIn(wanted, text)
        for wanted in ("**PASS**", "sampled 5 ns after the 50 % point", "0.9 VDD", "0.1 VDD",
                       "`DEADBEEF`", "`CA34BA78`", "`CA3456BE`", "fault detected", "d" * 64, "e" * 64,
                       "`21524110`", "`35014541`", "graded at 0.9 ns", "one ideal switch per storage node",
                       "nominal schematic-level functional smoke", "fixture PDK", "1" * 40):
            self.assertIn(wanted, text)


if __name__ == "__main__":
    unittest.main()
