import unittest

from fixtures import load_matrix
from responses import best_responses, reduce_game, scores


class AcceptanceTest(unittest.TestCase):
    def test_first_example(self):
        result = reduce_game(load_matrix("rush"))
        self.assertEqual((result.r1, result.r2), (("B",), ("B",)))
        a, b = scores(7 / 11, 6, 0)
        self.assertAlmostEqual(a, b)

    def test_normal_and_adjusted_keep_a_and_b(self):
        for name in ("normal", "adjusted_rush"):
            result = reduce_game(load_matrix(name))
            self.assertEqual((result.r1, result.r2), (("A", "B"), ("A", "B")))
            self.assertEqual([d.removed for d in result.log], ["W", "W"])

    def test_best_responses_for_both_players(self):
        matrix = load_matrix("normal")
        for player in (1, 2):
            self.assertEqual(best_responses(matrix, player, "A"), ("B",))
            self.assertEqual(best_responses(matrix, player, "B"), ("A",))

    def test_weak_dominance_is_not_deleted(self):
        result = reduce_game(load_matrix("boundary_k1"))
        self.assertIn("A", result.r1)
        self.assertIn("A", result.r2)

    def test_invalid_belief(self):
        with self.assertRaises(ValueError):
            scores(1.2, 6, 0)


if __name__ == "__main__":
    unittest.main()
