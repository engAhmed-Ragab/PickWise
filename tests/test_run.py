import unittest
from run import run

class AcceptanceTest(unittest.TestCase):
    @unittest.skip("Starter TODO: remove skip when the feature is implemented")
    def test_first_example(self):
        rows = run("split", 0)
        self.assertEqual(len(rows), 300)
        self.assertTrue(all(r["jobs"] == 2 and r["duplicate"] == 0 for r in rows))
