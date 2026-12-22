"""Read-only adapters for the optional PickWise Streamlit dashboard.

No game rules or agent policy are implemented here. Replays come from run.py.
"""
from random import Random

import agents
import equilibria
import metrics
import responses
import warehouse
from contracts import AgentState
from run import run, run_batch


def replay(policy, seed):
    return run(policy, seed)


def decisions(trace, t):
    """Recover the exact pre-decision states and draws for one logged round."""
    if not 1 <= t <= len(trace):
        raise ValueError("Round is outside this trace")
    row = trace[t - 1]
    prev = trace[t - 2] if t > 1 else None
    rng = Random(row["seed"])
    for _ in range(6 * (t - 1)):
        rng.random()
    result = []
    for rid, prior_key, belief_key, chosen_key, other_key in (
        (1, "x", "q1", "x", "y"), (2, "y", "q2", "y", "x")
    ):
        prior = prev[prior_key] if prev else "A"
        state = AgentState(rid, row[belief_key], prior)
        draws = tuple(rng.random() for _ in range(3))
        detail = agents.explain(state, row["policy"], row["b"], row["k"], draws)
        if detail["action"] != row[chosen_key]:
            raise RuntimeError("Agent explanation differs from production trace")
        after = agents.update(state, row[chosen_key], row[other_key])
        result.append(dict(detail, robot=rid, previous=prior, draws=draws, next_q=after.q))
    return result


def game_analysis(b, k):
    matrix = warehouse.matrix(b, k)
    return matrix, responses.reduce_game(matrix), equilibria.solve(matrix)


def batch_analysis(seeds=30):
    raw = run_batch(seeds)
    by_seed = metrics.summarize(raw)
    summary = metrics.aggregate(by_seed)
    pairs = metrics.paired_rush(by_seed)
    return summary, pairs, metrics.paired_summary(pairs)
