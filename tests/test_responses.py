import unittest
from responses import reduce_game, scores
from fixtures import load_matrix

class AcceptanceTest(unittest.TestCase):
    @unittest.skip("Starter TODO: remove skip when the feature is implemented")
    def test_first_example(self):
        result = reduce_game(load_matrix("rush"))
        self.assertEqual((result.r1, result.r2), (("B",), ("B",)))
        a, b = scores(7/11, 6, 0)
        self.assertAlmostEqual(a, b)
