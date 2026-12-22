"""M2: Pure best responses, strict dominance and expected payoffs."""
from contracts import ACTIONS, Action, Deletion, PayoffMatrix, Reduction

TOL = 1e-9


def _payoff(matrix: PayoffMatrix, player: int, own: Action, other: Action) -> float:
    """Payoff of the acting robot (1 or 2) for own action against other."""
    pair = (own, other) if player == 1 else (other, own)
    return matrix[pair][player - 1]


def best_responses(matrix: PayoffMatrix, player: int, opponent_action: Action) -> tuple[Action, ...]:
    """All best actions against opponent_action, ties kept, in A, B, W order."""
    if player not in (1, 2):
        raise ValueError("player must be 1 or 2")
    values = {a: _payoff(matrix, player, a, opponent_action) for a in ACTIONS}
    top = max(values.values())
    return tuple(a for a in ACTIONS if top - values[a] <= TOL)


def _find_deletion(matrix, survivors):
    """First strictly dominated action: check W first, then R1 before R2."""
    for removed in ("W", "A", "B"):
        for player in (1, 2):
            own = survivors[player]
            if removed not in own:
                continue
            for dominator in own:
                if dominator != removed and all(
                    _payoff(matrix, player, dominator, o)
                    - _payoff(matrix, player, removed, o) > TOL
                    for o in survivors[3 - player]
                ):
                    return Deletion(player, removed, dominator)
    return None


def reduce_game(matrix: PayoffMatrix) -> Reduction:
    """Iterated elimination of strictly dominated strategies, one at a time."""
    survivors = {1: list(ACTIONS), 2: list(ACTIONS)}
    log = []
    while (deletion := _find_deletion(matrix, survivors)) is not None:
        survivors[deletion.player].remove(deletion.removed)
        log.append(deletion)
    return Reduction(tuple(survivors[1]), tuple(survivors[2]), log)


def scores(q: float, b: float, k: float) -> tuple[float, float]:
    """Expected (A, B) payoffs when the other robot picks A with probability q.

    Assumes W is already eliminated.
    """
    if not 0 <= q <= 1:
        raise ValueError("q must be between 0 and 1")
    return 2 * q + (8 + k) * (1 - q), (b - k) * q + (b / 2 - 2) * (1 - q)
