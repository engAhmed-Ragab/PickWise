import unittest
from agents import update
from contracts import AgentState

class AcceptanceTest(unittest.TestCase):
    @unittest.skip("Starter TODO: remove skip when the feature is implemented")
    def test_first_example(self):
        state = update(AgentState(1), "B", "A")
        self.assertAlmostEqual(state.q, 0.6)
        self.assertEqual(state.previous, "B")
