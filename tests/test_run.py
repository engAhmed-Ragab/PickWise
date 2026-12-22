import contextlib
import io
import unittest
from random import Random
from unittest.mock import patch

import agents
import metrics
import warehouse
from run import POLICIES, run, run_batch, validate_batch, validate_model


class AcceptanceTest(unittest.TestCase):
    def test_first_example(self):
        rows = run("split", 0)
        self.assertEqual(len(rows), 300)
        self.assertTrue(all(r["jobs"] == 2 and r["duplicate"] == 0 for r in rows))
        self.assertTrue(all(r["r1"] + r["r2"] == 30 for r in rows[100:200]))

    def test_known_pair(self):
        rows = run("split", 0)[:2]
        for row, (x, y) in zip(rows, [("A", "A"), ("A", "B")]):
            row.update(x=x, y=y)
            row["r1"], row["r2"], row["jobs"], row["duplicate"] = warehouse.resolve(x, y, 6, 0)
        result = metrics.summarize(rows)[0]
        self.assertEqual(result["throughput"], 1.5)
        self.assertEqual(result["duplicate_rate"], 50)
        self.assertEqual(result["team_payoff"], 9)
        self.assertEqual(result["reward_gap"], 1)

    def test_phase_boundaries(self):
        rows = run("transfer", 0)
        for t, expected in ((1, ("normal", 6, 0)), (100, ("normal", 6, 0)),
                            (101, ("rush", 22, 2)), (200, ("rush", 22, 2)),
                            (201, ("recovery", 6, 0)), (300, ("recovery", 6, 0))):
            row = rows[t - 1]
            self.assertEqual((row["phase"], row["b"], row["k"]), expected)

    def test_old_beliefs_and_memory(self):
        rows = run("split", 0)
        self.assertEqual((rows[0]["q1"], rows[0]["q2"]), (.5, .5))
        self.assertAlmostEqual(rows[1]["q1"], .4)
        self.assertAlmostEqual(rows[1]["q2"], .6)
        for previous, current in zip(rows, rows[1:]):
            self.assertAlmostEqual(current["q1"], .8 * previous["q1"] + .2 * (previous["y"] == "A"))
            self.assertAlmostEqual(current["q2"], .8 * previous["q2"] + .2 * (previous["x"] == "A"))

    def test_draw_order_even_for_deterministic_policy(self):
        with patch("agents.choose", wraps=agents.choose) as choose:
            run("split", 4)
        rng = Random(4)
        self.assertEqual(choose.call_count, 600)
        for idx, call in enumerate(choose.call_args_list):
            self.assertEqual(call.args[0].robot_id, idx % 2 + 1)
            self.assertEqual(call.args[4], (rng.random(), rng.random(), rng.random()))

    def test_reproducibility(self):
        self.assertEqual(run("adaptive", 7), run("adaptive", 7))
        self.assertNotEqual([r["x"] for r in run("uniform", 7)],
                            [r["x"] for r in run("uniform", 8)])

    def test_same_seed_before_intervention(self):
        for seed in range(30):
            adaptive, transfer = run("adaptive", seed), run("transfer", seed)
            for a, b in zip(adaptive[:100], transfer[:100]):
                self.assertEqual({k: v for k, v in a.items() if k != "policy"},
                                 {k: v for k, v in b.items() if k != "policy"})

    def test_recovery_time(self):
        rows = run("split", 0)[200:]
        self.assertEqual(metrics.recovery_time(rows), 10)
        delayed = [dict(r, jobs=0 if r["t"] < 206 else 2) for r in rows]
        self.assertEqual(metrics.recovery_time(delayed), 14)
        self.assertIsNone(metrics.recovery_time(run("greedy", 0)))
        self.assertIsNone(metrics.recovery_time(rows[:9]))

    def test_cross_seed_sample_sd_and_pairs(self):
        summaries = []
        for seed, value in enumerate((1.0, 2.0)):
            summaries.append(dict(policy="adaptive", seed=seed, phase="rush", rounds=100,
                                  throughput=value, duplicate_rate=0, team_payoff=0,
                                  reward_gap=0, recovery_time=None))
            summaries.append(dict(summaries[-1], policy="transfer", throughput=1.5))
        aggregate = metrics.aggregate(summaries)[0]
        self.assertEqual(aggregate["throughput_mean"], 1.5)
        self.assertAlmostEqual(aggregate["throughput_sd"], 2 ** -.5)
        paired = metrics.paired_summary(metrics.paired_rush(summaries))
        self.assertEqual(paired["mean_difference"], 0)
        self.assertEqual((paired["positive"], paired["negative"], paired["zero"]), (1, 1, 0))
        with self.assertRaises(ValueError):
            metrics.paired_rush(summaries[:-1])

    def test_model_alignment(self):
        validate_model()

    def test_invalid_inputs(self):
        for policy, seed in (("unknown", 0), ("split", -1), ("split", True)):
            with self.assertRaises(ValueError):
                run(policy, seed)
        with self.assertRaises(ValueError):
            run_batch(0)
        row = run("split", 0)[0]
        with self.assertRaises(ValueError):
            metrics.summarize([row, row])


class FullBatchTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = run_batch(30)
        cls.summaries = metrics.summarize(cls.rows)

    def test_full_cardinality(self):
        self.assertEqual(len(self.rows), 54000)
        self.assertEqual(len({(r["policy"], r["seed"], r["t"]) for r in self.rows}), 54000)
        self.assertEqual(len(self.summaries), 540)
        self.assertEqual(len(metrics.aggregate(self.summaries)), 18)
        self.assertEqual(len(metrics.paired_rush(self.summaries)), 30)

    def test_reject_missing_record(self):
        with self.assertRaises(ValueError):
            validate_batch(self.rows[:-1], 30)

    def test_pilot_regression(self):
        # pilot.py prints its reference summary on import.
        with contextlib.redirect_stdout(io.StringIO()):
            from pilot import play
        actual = [(r["t"], r["jobs"], r["duplicate"], r["r1"] + r["r2"]) for r in self.rows]
        expected = [record for p in POLICIES for s in range(30) for record in play(p, s)]
        self.assertEqual(actual, expected)


if __name__ == "__main__":
    unittest.main()
