"""Acceptance and regression tests for the M1 warehouse model."""
import unittest
from itertools import product
from math import inf, nan

from contracts import ACTIONS
from fixtures import load_matrix
from warehouse import matrix, phase_for, resolve

SCENARIOS = (
    ("normal", 6, 0),
    ("rush", 22, 0),
    ("adjusted_rush", 22, 2),
    ("boundary_k1", 22, 1),
)
POLICIES = ("greedy", "uniform", "nash", "adaptive", "transfer", "split")


class WarehouseTests(unittest.TestCase):
    def test_normal_split(self):
        self.assertEqual(resolve("A", "B", 6, 0), (8, 6, 2, 0))
        self.assertEqual(resolve("B", "A", 6, 0), (6, 8, 2, 0))

    def test_duplicate_orders(self):
        self.assertEqual(resolve("A", "A", 6, 0), (2, 2, 1, 1))
        self.assertEqual(resolve("B", "B", 6, 0), (1, 1, 1, 1))
        self.assertEqual(resolve("B", "B", 22, 2), (9, 9, 1, 1))

    def test_waiting(self):
        for x, y, expected in (
            ("W", "W", (0, 0, 0, 0)),
            ("W", "A", (0, 8, 1, 0)),
            ("A", "W", (8, 0, 1, 0)),
            ("W", "B", (0, 22, 1, 0)),
            ("B", "W", (22, 0, 1, 0)),
        ):
            with self.subTest(x=x, y=y):
                self.assertEqual(resolve(x, y, 22, 2), expected)

    def test_adjusted_split(self):
        self.assertEqual(resolve("A", "B", 22, 2), (10, 20, 2, 0))
        self.assertEqual(resolve("B", "A", 22, 2), (20, 10, 2, 0))

    def test_all_matrices_match_reference_fixtures(self):
        for name, b, k in SCENARIOS:
            with self.subTest(scenario=name):
                expected = load_matrix(name)
                actual = matrix(b, k)
                self.assertEqual(actual, expected)
                self.assertEqual(list(actual), list(product(ACTIONS, repeat=2)))

    def test_every_profile_has_correct_jobs_and_duplicate_flag(self):
        for name, b, k in SCENARIOS:
            for x, y in product(ACTIONS, repeat=2):
                with self.subTest(scenario=name, x=x, y=y):
                    _, _, jobs, duplicate = resolve(x, y, b, k)
                    self.assertEqual(jobs, len({x, y} - {"W"}))
                    self.assertEqual(duplicate, int(x == y and x != "W"))

    def test_reward_symmetry_and_conservation_for_every_profile(self):
        for name, b, k in SCENARIOS:
            for x, y in product(ACTIONS, repeat=2):
                with self.subTest(scenario=name, x=x, y=y):
                    r1, r2, jobs, duplicate = resolve(x, y, b, k)
                    self.assertEqual(resolve(y, x, b, k), (r2, r1, jobs, duplicate))
                    claimed = {x, y}
                    order_value = 8 * ("A" in claimed) + b * ("B" in claimed)
                    self.assertAlmostEqual(r1 + r2, order_value - 4 * duplicate)
                    self.assertEqual(resolve(x, y, b, k), (r1, r2, jobs, duplicate))

    def test_transfer_only_changes_successful_splits(self):
        for k in (0, 1, 1.25, 2, 4, 22):
            for x, y in product(ACTIONS, repeat=2):
                with self.subTest(k=k, x=x, y=y):
                    before = resolve(x, y, 22, 0)
                    after = resolve(x, y, 22, k)
                    if (x, y) == ("A", "B"):
                        self.assertEqual(after, (8 + k, 22 - k, 2, 0))
                    elif (x, y) == ("B", "A"):
                        self.assertEqual(after, (22 - k, 8 + k, 2, 0))
                    else:
                        self.assertEqual(before, after)
                    self.assertAlmostEqual(sum(before[:2]), sum(after[:2]))

    def test_phase_schedule_for_all_1800_round_policy_pairs(self):
        for policy in POLICIES:
            for t in range(1, 301):
                with self.subTest(policy=policy, t=t):
                    if t <= 100:
                        expected = ("normal", 6, 0)
                    elif t <= 200:
                        expected = ("rush", 22, 2 if policy == "transfer" else 0)
                    else:
                        expected = ("recovery", 6, 0)
                    self.assertEqual(phase_for(t, policy), expected)

    def test_invalid_actions(self):
        for x, y in (("C", "A"), ("B", "wait"), ("a", "A"), (None, "W")):
            with self.subTest(x=x, y=y):
                with self.assertRaises(ValueError):
                    resolve(x, y, 6, 0)

    def test_invalid_reward_parameters(self):
        for b, k in ((-1, 0), (6, -1), (6, 7), (nan, 0), (inf, 0),
                     (6, nan), (6, inf), ("6", 0), (6, True)):
            with self.subTest(b=b, k=k):
                with self.assertRaises(ValueError):
                    resolve("A", "B", b, k)
                with self.assertRaises(ValueError):
                    matrix(b, k)

    def test_invalid_rounds_and_policies(self):
        for t in (0, 301, -1, 1.5, "100", True):
            with self.subTest(t=t):
                with self.assertRaises(ValueError):
                    phase_for(t, "transfer")
        with self.assertRaises(ValueError):
            phase_for(101, "unknown")


if __name__ == "__main__":
    unittest.main()
