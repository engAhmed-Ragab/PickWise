import unittest

from equilibria import observed_normal, solve
from fixtures import load_matrix


class AcceptanceTest(unittest.TestCase):
    def test_first_example(self):
        result = solve(load_matrix("normal"))
        self.assertEqual(set(result.pure), {("A", "B"), ("B", "A")})
        self.assertIsNotNone(result.mixed)
        self.assertAlmostEqual(result.mixed[0], 7 / 11)
        self.assertAlmostEqual(result.mixed[1], 7 / 11)

    def test_unadjusted_rush(self):
        result = solve(load_matrix("rush"))
        self.assertEqual(set(result.pure), {("B", "B")})
        self.assertIsNone(result.mixed)

    def test_adjusted_rush(self):
        result = solve(load_matrix("adjusted_rush"))
        self.assertEqual(set(result.pure), {("A", "B"), ("B", "A")})
        self.assertIsNotNone(result.mixed)
        self.assertAlmostEqual(result.mixed[0], 1 / 19)
        self.assertAlmostEqual(result.mixed[1], 1 / 19)

    def test_rush_threshold_keeps_tied_pure_equilibria(self):
        result = solve(load_matrix("boundary_k1"))
        self.assertEqual(set(result.pure), {("A", "B"), ("B", "A"), ("B", "B")})
        self.assertIsNone(result.mixed)

    def test_equal_payoffs_do_not_define_a_unique_mixture(self):
        indifferent = {
            (x, y): (int(x != "W"), int(y != "W"))
            for x, y in load_matrix("normal")
        }
        result = solve(indifferent)
        self.assertEqual(set(result.pure), {("A", "A"), ("A", "B"), ("B", "A"), ("B", "B")})
        self.assertIsNone(result.mixed)

    def test_better_wait_deviation_excludes_candidates(self):
        normal = load_matrix("normal")
        for wait_cell, payoff, excluded_split in (
            (("W", "B"), (20, 6), ("A", "B")),
            (("B", "W"), (6, 20), ("B", "A")),
        ):
            with self.subTest(wait_cell=wait_cell):
                result = solve(normal | {wait_cell: payoff})
                self.assertNotIn(excluded_split, result.pure)
                self.assertIsNone(result.mixed)

    def test_observed_normal_includes_off_path_reply(self):
        self.assertEqual(observed_normal(load_matrix("normal")), ("A", {"A": "B", "B": "A"}))

    def test_observed_rush(self):
        self.assertEqual(observed_normal(load_matrix("rush")), ("B", {"A": "B", "B": "B"}))
