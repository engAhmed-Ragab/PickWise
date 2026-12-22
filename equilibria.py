"""M3: Pure/mixed Nash equilibria and observed sequential choice."""
from math import isclose
from responses import best_responses
from contracts import ACTIONS, Action, EquilibriumResult, PayoffMatrix



ORDER_ACTIONS: tuple[Action, ...] = ("A", "B")


def solve(matrix: PayoffMatrix) -> EquilibriumResult:
    # For each move y by R2, find R1's best replies.
    replies_r1 = {y: best_responses(matrix, 1, y) for y in ACTIONS}

    # For each move x by R1, find R2's best replies.
    replies_r2 = {x: best_responses(matrix, 2, x) for x in ACTIONS}

    candidates = [
        (x, y)
        for x in ACTIONS
        for y in replies_r2[x]
        if x in replies_r1[y]
    ]
    pure = [
        (x, y)
        for x, y in candidates
        if all(matrix[x, y][0] >= matrix[move, y][0] for move in ACTIONS)
        and all(matrix[x, y][1] >= matrix[x, move][1] for move in ACTIONS)
    ]

    q_r2 = _indifference_probability(
        (matrix["A", "A"][0], matrix["A", "B"][0]),
        (matrix["B", "A"][0], matrix["B", "B"][0]),
        (matrix["W", "A"][0], matrix["W", "B"][0]),
    )
    p_r1 = _indifference_probability(
        (matrix["A", "A"][1], matrix["B", "A"][1]),
        (matrix["A", "B"][1], matrix["B", "B"][1]),
        (matrix["A", "W"][1], matrix["B", "W"][1]),
    )
    mixed = (p_r1, q_r2) if p_r1 is not None and q_r2 is not None else None
    return EquilibriumResult(pure=pure, mixed=mixed)


def _indifference_probability(
    payoff_a: tuple[float, float],
    payoff_b: tuple[float, float],
    payoff_w: tuple[float, float],
) -> float | None:
    """Find the other robot's probability of A. Each payoff pair is vs A or B."""
    gap_at_a = payoff_a[0] - payoff_b[0]
    gap_at_b = payoff_a[1] - payoff_b[1]
    if gap_at_a == gap_at_b:
        return None

    q = gap_at_b / (gap_at_b - gap_at_a)
    if not 0 < q < 1:
        return None

    score_a = q * payoff_a[0] + (1 - q) * payoff_a[1]
    score_b = q * payoff_b[0] + (1 - q) * payoff_b[1]
    score_w = q * payoff_w[0] + (1 - q) * payoff_w[1]
    if not isclose(score_a, score_b, rel_tol=0, abs_tol=1e-9):
        return None
    if score_w > score_a + 1e-9:
        return None
    return q


def observed_normal(matrix: PayoffMatrix) -> tuple[Action, dict[Action, Action]]:
    """Solve the observed A/B game by backward induction. Ties favor A."""
    replies = {
        x: max(ORDER_ACTIONS, key=lambda y: matrix[x, y][1])
        for x in ORDER_ACTIONS
    }
    first_action = max(ORDER_ACTIONS, key=lambda x: matrix[x, replies[x]][0])
    return first_action, replies
