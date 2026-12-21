import unittest
from warehouse import resolve, matrix
from fixtures import load_matrix

class AcceptanceTest(unittest.TestCase):
    @unittest.skip("Starter TODO: remove skip when the feature is implemented")
    def test_first_example(self):
        self.assertEqual(resolve("A", "B", 6, 0), (8, 6, 2, 0))
        self.assertEqual(matrix(22, 2), load_matrix("adjusted_rush"))
