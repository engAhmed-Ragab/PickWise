import unittest
from equilibria import solve
from fixtures import load_matrix

class AcceptanceTest(unittest.TestCase):
    @unittest.skip("Starter TODO: remove skip when the feature is implemented")
    def test_first_example(self):
        result = solve(load_matrix("normal"))
        self.assertEqual(set(result.pure), {("A", "B"), ("B", "A")})
        self.assertAlmostEqual(result.mixed[0], 7/11)
        self.assertAlmostEqual(result.mixed[1], 7/11)
