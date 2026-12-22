import unittest
from random import Random

from agents import Explanation, _build_trace, choose, explain, update
from contracts import AgentState
from responses import scores
from warehouse import A_VALUE, phase_for

POLICIES = ("greedy", "uniform", "nash", "adaptive", "transfer", "split")


class UpdateTests(unittest.TestCase):
    def test_first_example(self):
        state = update(AgentState(1), "B", "A")
        self.assertAlmostEqual(state.q, 0.6)
        self.assertEqual(state.previous, "B")

    def test_observing_b_lowers_belief(self):
        state = update(AgentState(2), "A", "B")
        self.assertAlmostEqual(state.q, 0.4)
        self.assertEqual(state.previous, "A")

    def test_opposite_evidence_chain(self):
        state = update(AgentState(1), "B", "A")
        state = update(state, "B", "A")
        self.assertAlmostEqual(state.q, 0.68)
        self.assertEqual(state.previous, "B")

    def test_update_returns_new_state(self):
        old = AgentState(1)
        new = update(old, "B", "A")
        self.assertIsNot(new, old)
        self.assertEqual((old.q, old.previous), (0.5, "A"))
        self.assertAlmostEqual(new.q, 0.6)
        self.assertEqual(new.previous, "B")

    def test_update_accepts_wait_as_own_and_other(self):
        own_wait = update(AgentState(1), "W", "A")
        self.assertEqual(own_wait.previous, "W")
        self.assertAlmostEqual(own_wait.q, 0.6)
        other_wait = update(AgentState(1), "A", "W")
        self.assertEqual(other_wait.previous, "A")
        self.assertAlmostEqual(other_wait.q, 0.4)

    def test_update_rejects_invalid_actions(self):
        with self.assertRaises(ValueError):
            update(AgentState(1), "X", "A")
        with self.assertRaises(ValueError):
            update(AgentState(1), "A", "X")
        with self.assertRaises(ValueError):
            update("not a state", "A", "B")


class ValidationTests(unittest.TestCase):
    def test_unknown_policy(self):
        with self.assertRaises(ValueError):
            choose(AgentState(1), "random", 6, 0, (0.5, 0.5, 0.5))

    def test_invalid_robot_id(self):
        for robot_id in (0, 3, -1, True):
            with self.assertRaises(ValueError):
                choose(AgentState(robot_id), "greedy", 6, 0, (0.5, 0.5, 0.5))

    def test_invalid_previous_and_belief(self):
        with self.assertRaises(ValueError):
            choose(AgentState(1, previous="X"), "adaptive", 6, 0, (0.5, 0.5, 0.5))
        for q in (-0.01, 1.01, float("nan"), float("inf"), True):
            with self.assertRaises(ValueError):
                choose(AgentState(1, q=q), "adaptive", 6, 0, (0.5, 0.5, 0.5))

    def test_invalid_draws(self):
        state = AgentState(1)
        bad_draws = [
            (0.1, 0.2),
            (0.1, 0.2, 0.3, 0.4),
            (0.1, 0.2, 1.0),
            (-0.1, 0.2, 0.3),
            (0.1, 0.2, float("nan")),
            (0.1, 0.2, float("inf")),
            (0.1, 0.2, True),
            "abc",
            None,
        ]
        for draws in bad_draws:
            with self.assertRaises(ValueError):
                choose(state, "adaptive", 6, 0, draws)

    def test_invalid_reward_parameters(self):
        cases = [(-1, 0), (22, 23), (6, -0.1), (float("nan"), 0), (float("inf"), 0),
                 (True, 0), ("22", 0)]
        for b, k in cases:
            with self.assertRaises(ValueError):
                choose(AgentState(1), "greedy", b, k, (0.5, 0.5, 0.5))


class DeterministicPolicyTests(unittest.TestCase):
    def test_greedy_uses_posted_values_with_tie_to_a(self):
        state = AgentState(1)
        self.assertEqual(choose(state, "greedy", 6, 0, (0.5, 0.5, 0.5)), "A")
        self.assertEqual(choose(state, "greedy", 22, 0, (0.5, 0.5, 0.5)), "B")
        self.assertEqual(choose(state, "greedy", A_VALUE, 0, (0.5, 0.5, 0.5)), "A")
        self.assertEqual(choose(state, "greedy", 22, 0, (0.99, 0.0, 0.0)), "B")

    def test_uniform_boundaries(self):
        state = AgentState(1)
        self.assertEqual(choose(state, "uniform", 6, 0, (0.0, 0.9, 0.9)), "A")
        self.assertEqual(choose(state, "uniform", 6, 0, (0.4999, 0.9, 0.9)), "A")
        self.assertEqual(choose(state, "uniform", 6, 0, (0.5, 0.9, 0.9)), "B")
        self.assertEqual(choose(state, "uniform", 6, 0, (0.9999, 0.9, 0.9)), "B")

    def test_nash_normal_and_recovery_threshold(self):
        state = AgentState(1)
        for b in (6, 6.0):
            self.assertEqual(choose(state, "nash", b, 0, (0.0, 0.9, 0.9)), "A")
            self.assertEqual(choose(state, "nash", b, 0, (7 / 11 - 1e-9, 0.9, 0.9)), "A")
            self.assertEqual(choose(state, "nash", b, 0, (7 / 11, 0.9, 0.9)), "B")
            self.assertEqual(choose(state, "nash", b, 0, (0.9, 0.9, 0.9)), "B")

    def test_nash_rush_always_b(self):
        for u in (0.0, 0.1, 0.5, 7 / 11, 0.99):
            self.assertEqual(choose(AgentState(1), "nash", 22, 0, (u, 0.9, 0.9)), "B")

    def test_split_assigns_by_robot_id(self):
        for robot_id, expected in ((1, "A"), (2, "B")):
            state = AgentState(robot_id, q=0.9, previous="W")
            for draws in ((0.0, 0.0, 0.0), (0.9, 0.9, 0.9)):
                self.assertEqual(choose(state, "split", 22, 2, draws), expected)


class AdaptivePolicyTests(unittest.TestCase):
    def test_normal_first_decision_is_a(self):
        state = AgentState(1, q=0.5, previous="A")
        self.assertEqual(choose(state, "adaptive", 6, 0, (0.9, 0.9, 0.9)), "A")

    def test_rush_without_transfer_is_b(self):
        state = AgentState(1, q=0.5, previous="A")
        self.assertEqual(choose(state, "adaptive", 22, 0, (0.9, 0.9, 0.9)), "B")

    def test_transfer_does_not_hardcode_a_at_q_half(self):
        # b=22, k=2, q=0.5: E_A = 6.0, E_B = 14.5, so B remains the best response.
        state = AgentState(1, q=0.5, previous="A")
        self.assertEqual(choose(state, "transfer", 22, 2, (0.9, 0.9, 0.9)), "B")
        info = explain(state, "transfer", 22, 2, (0.9, 0.9, 0.9))
        self.assertEqual(info["scores"], (6.0, 14.5))

    def test_tie_favours_a(self):
        state = AgentState(1, q=7 / 11, previous="B")
        info = explain(state, "adaptive", 6, 0, (0.9, 0.9, 0.9))
        self.assertEqual(info["best_response"], "A")
        self.assertEqual(info["action"], "A")
        self.assertEqual(choose(state, "adaptive", 6, 0, (0.9, 0.9, 0.9)), "A")

    def test_inertia_retains_previous(self):
        # q=0.5, b=6: best response is A, previous is B.
        state = AgentState(1, q=0.5, previous="B")
        self.assertEqual(choose(state, "adaptive", 6, 0, (0.9, 0.1, 0.9)), "B")
        self.assertEqual(choose(state, "adaptive", 6, 0, (0.9, 0.35, 0.9)), "A")

    def test_exploration_overrides_inertia(self):
        state = AgentState(1, q=0.5, previous="A")
        info = explain(state, "adaptive", 6, 0, (0.7, 0.1, 0.0))
        self.assertTrue(info["inertia"])
        self.assertTrue(info["exploration"])
        self.assertEqual(info["action"], "B")
        self.assertEqual(choose(state, "adaptive", 6, 0, (0.2, 0.1, 0.0)), "A")
        # w=0.04 is not below the 0.04 threshold: no exploration.
        self.assertEqual(choose(state, "adaptive", 6, 0, (0.7, 0.1, 0.04)), "A")

    def test_inertia_with_previous_wait_keeps_best_response(self):
        state = AgentState(1, q=0.5, previous="W")
        self.assertEqual(choose(state, "adaptive", 6, 0, (0.9, 0.1, 0.9)), "A")
        self.assertEqual(choose(state, "adaptive", 22, 0, (0.9, 0.1, 0.9)), "B")
        self.assertEqual(choose(state, "transfer", 22, 2, (0.9, 0.1, 0.9)), "B")
        info = explain(state, "adaptive", 6, 0, (0.9, 0.1, 0.9))
        self.assertFalse(info["inertia"])
        self.assertEqual(info["action"], "A")
        self.assertIn("previous W", info["reason"])
        self.assertEqual(info["best_response"], "A")

    def test_no_policy_ever_emits_wait(self):
        for policy in POLICIES:
            for q in (0.0, 0.05, 0.5, 1 / 19, 7 / 11, 0.95, 1.0):
                for previous in ("A", "B", "W"):
                    for draws in ((0.0, 0.0, 0.0), (0.5, 0.5, 0.5),
                                  (0.99, 0.99, 0.99), (0.7, 0.1, 0.0)):
                        for b, k in ((6, 0), (22, 0), (22, 2)):
                            for robot_id in (1, 2):
                                state = AgentState(robot_id, q=q, previous=previous)
                                action = choose(state, policy, b, k, draws)
                                self.assertIn(action, ("A", "B"))


class TimingAndRepeatabilityTests(unittest.TestCase):
    def test_choose_is_pure_and_does_not_mutate_state(self):
        state = AgentState(1, q=0.42, previous="B")
        draws = (0.3, 0.6, 0.02)
        first = choose(state, "adaptive", 22, 2, draws)
        second = choose(state, "adaptive", 22, 2, draws)
        self.assertEqual(first, second)
        self.assertEqual((state.q, state.previous), (0.42, "B"))

    def test_transfer_matches_adaptive_before_rush(self):
        def run(policy):
            rng = Random(7)
            states = {1: AgentState(1), 2: AgentState(2)}
            trace = []
            for t in range(1, 101):
                _, b, k = phase_for(t, policy)
                draws = {rid: (rng.random(), rng.random(), rng.random())
                         for rid in (1, 2)}
                actions = {rid: choose(states[rid], policy, b, k, draws[rid])
                           for rid in (1, 2)}
                trace.append((actions[1], actions[2], states[1].q, states[2].q))
                states = {
                    1: update(states[1], actions[1], actions[2]),
                    2: update(states[2], actions[2], actions[1]),
                }
            return trace

        self.assertEqual(run("adaptive"), run("transfer"))

    def test_repeatability_with_fixed_seed(self):
        def run(seed):
            rng = Random(seed)
            states = {1: AgentState(1), 2: AgentState(2)}
            trace = []
            for t in range(1, 301):
                _, b, k = phase_for(t, "transfer")
                draws = {rid: (rng.random(), rng.random(), rng.random())
                         for rid in (1, 2)}
                actions = {rid: choose(states[rid], "transfer", b, k, draws[rid])
                           for rid in (1, 2)}
                trace.append((actions[1], actions[2], states[1].q, states[2].q))
                states = {
                    1: update(states[1], actions[1], actions[2]),
                    2: update(states[2], actions[2], actions[1]),
                }
            return trace

        self.assertEqual(run(0), run(0))
        self.assertNotEqual(run(0), run(1))

    def test_nash_sampling_matches_seven_elevenths(self):
        rng = Random(2026)
        n = 10_000
        a_count = sum(
            choose(AgentState(1), "nash", 6, 0, (rng.random(), rng.random(), rng.random()))
            == "A"
            for _ in range(n)
        )
        self.assertLess(abs(a_count / n - 7 / 11), 0.03)


class ExplainTests(unittest.TestCase):
    def test_explain_matches_choose_for_every_policy(self):
        draw_cases = [(0.0, 0.0, 0.0), (0.2, 0.1, 0.01),
                      (0.7, 0.9, 0.9), (0.99, 0.34, 0.03)]
        states = (AgentState(1), AgentState(2, q=7 / 11, previous="B"),
                  AgentState(1, q=0.2, previous="W"))
        for policy in POLICIES:
            for state in states:
                for b, k in ((6, 0), (22, 0), (22, 2)):
                    for draws in draw_cases:
                        info = explain(state, policy, b, k, draws)
                        self.assertIsInstance(info, dict)
                        self.assertEqual(set(info), set(Explanation.__annotations__))
                        self.assertEqual(info["action"], choose(state, policy, b, k, draws))
                        self.assertEqual(info["policy"], policy)
                        self.assertEqual(info["q"], state.q)
                        self.assertIn(info["action"], ("A", "B"))
                        self.assertTrue(info["reason"])

    def test_adaptive_explanation_fields(self):
        # q=0.5, b=6, k=0: E_A=5.0, E_B=3.5; inertia keeps previous B;
        # exploration then overrides with u=0.2 -> A.
        state = AgentState(1, q=0.5, previous="B")
        info = explain(state, "adaptive", 6, 0, (0.2, 0.1, 0.01))
        self.assertEqual(info["scores"], (5.0, 3.5))
        self.assertEqual(info["best_response"], "A")
        self.assertTrue(info["inertia"])
        self.assertTrue(info["exploration"])
        self.assertEqual(info["action"], "A")
        self.assertIn("exploration", info["reason"])

    def test_deterministic_explanations_have_no_scores(self):
        info = explain(AgentState(1), "greedy", 22, 0, (0.5, 0.5, 0.5))
        self.assertIsNone(info["scores"])
        self.assertIsNone(info["best_response"])
        self.assertFalse(info["inertia"])
        self.assertFalse(info["exploration"])
        self.assertEqual(info["action"], "B")

    def test_explain_uses_scores_from_m2(self):
        state = AgentState(1, q=0.5, previous="A")
        for policy, b, k in (("adaptive", 6, 0), ("adaptive", 22, 0), ("transfer", 22, 2)):
            info = explain(state, policy, b, k, (0.9, 0.9, 0.9))
            self.assertEqual(info["scores"], scores(state.q, b, k))


class TraceTests(unittest.TestCase):
    def test_trace_has_fifteen_rounds_95_to_109(self):
        rows = _build_trace()
        self.assertEqual(len(rows), 15)
        self.assertEqual([r["t"] for r in rows], list(range(95, 110)))
        self.assertEqual([r["phase"] for r in rows], ["normal"] * 6 + ["rush"] * 9)
        self.assertEqual([r["k"] for r in rows], [0.0] * 6 + [2.0] * 9)
        self.assertEqual([r["b"] for r in rows], [6.0] * 6 + [22.0] * 9)
        for row in rows:
            self.assertEqual(row["policy"], "transfer")
            self.assertEqual(row["seed"], 0)
            self.assertEqual(row["robot_id"], 1)
            self.assertIn(row["action"], ("A", "B"))
            ea, eb = scores(row["q"], row["b"], row["k"])
            self.assertAlmostEqual(row["expected_a"], ea)
            self.assertAlmostEqual(row["expected_b"], eb)
            self.assertTrue(0 <= row["q"] <= 1)

    def test_trace_reproduces_independent_replay(self):
        rng = Random(0)
        states = {1: AgentState(1), 2: AgentState(2)}
        expected = []
        for t in range(1, 110):
            _, b, k = phase_for(t, "transfer")
            draws = {rid: (rng.random(), rng.random(), rng.random())
                     for rid in (1, 2)}
            actions = {rid: choose(states[rid], "transfer", b, k, draws[rid])
                       for rid in (1, 2)}
            if 95 <= t <= 109:
                expected.append(states[1].q)
            states = {
                1: update(states[1], actions[1], actions[2]),
                2: update(states[2], actions[2], actions[1]),
            }
        # Row q values must equal the pre-update beliefs from the replay above
        # (a post-update implementation would differ by one update step).
        rows = _build_trace()
        self.assertEqual([r["q"] for r in rows], expected)

    def test_trace_is_deterministic(self):
        self.assertEqual(_build_trace(), _build_trace())


if __name__ == "__main__":
    unittest.main()
