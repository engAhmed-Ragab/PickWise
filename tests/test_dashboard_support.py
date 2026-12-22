"""Dashboard adapters: use the real production functions, not mock results."""
import unittest

import dashboard_support as dashboard
import metrics
from run import run, run_batch


class DashboardSupportTests(unittest.TestCase):
    def test_all_replays_match_production(self):
        for p in metrics.POLICIES:
            with self.subTest(policy=p):
                self.assertEqual(dashboard.replay(p, 0), run(p, 0))

    def test_rush_transition(self):
        a, b = dashboard.replay("adaptive", 0), dashboard.replay("transfer", 0)
        self.assertEqual((a[99]["x"], a[99]["y"]), (b[99]["x"], b[99]["y"]))
        self.assertEqual((a[100]["x"], a[100]["y"], a[100]["jobs"]), ("B", "B", 1))
        self.assertEqual((b[100]["x"], b[100]["y"], b[100]["jobs"]), ("A", "B", 2))

    def test_decisions_reproduce_every_policy(self):
        for p in metrics.POLICIES:
            trace = dashboard.replay(p, 0)
            for t in (1, 100, 101, 109, 200, 201, 300):
                d1, d2 = dashboard.decisions(trace, t)
                self.assertEqual((d1["action"], d2["action"]), (trace[t-1]["x"], trace[t-1]["y"]))
                if t < len(trace):
                    self.assertEqual((d1["next_q"], d2["next_q"]), (trace[t]["q1"], trace[t]["q2"]))

    def test_model_matches_scenarios(self):
        for b, k, pure in (
            (6, 0, {("A", "B"), ("B", "A")}),
            (22, 0, {("B", "B")}),
            (22, 2, {("A", "B"), ("B", "A")}),
        ):
            _matrix, _reduction, solved = dashboard.game_analysis(b, k)
            self.assertEqual(set(solved.pure), pure)

    def test_batch_matches_production(self):
        rows = run_batch(2)
        per_seed = metrics.summarize(rows)
        expected = metrics.aggregate(per_seed)
        expected_pairs = metrics.paired_rush(per_seed)
        self.assertEqual(dashboard.batch_analysis(2), (expected, expected_pairs, metrics.paired_summary(expected_pairs)))

    def test_invalid_round(self):
        trace = dashboard.replay("transfer", 0)
        for t in (0,301):
            with self.assertRaises(ValueError):
                dashboard.decisions(trace,t)
