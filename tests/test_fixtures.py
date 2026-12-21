import unittest
from contracts import ACTIONS
from fixtures import load_matrix

class FixtureTests(unittest.TestCase):
    def test_all_profiles(self):
        for name in ("normal", "rush", "adjusted_rush", "boundary_k1"):
            with self.subTest(name=name):
                mat = load_matrix(name)
                self.assertEqual(set(mat), {(x, y) for x in ACTIONS for y in ACTIONS})
                for (x, y), payoff in mat.items():
                    self.assertEqual(payoff, mat[(y, x)][::-1])

    def test_known_values(self):
        self.assertEqual(load_matrix("normal")[("A", "B")], (8, 6))
        self.assertEqual(load_matrix("rush")[("B", "B")], (9, 9))
        self.assertEqual(load_matrix("adjusted_rush")[("A", "B")], (10, 20))
        self.assertEqual(load_matrix("boundary_k1")[("A", "B")][0], 9)

if __name__ == "__main__":
    unittest.main()
