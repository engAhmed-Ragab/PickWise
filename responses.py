"""M2: Pure best responses, strict dominance and expected payoffs."""
from contracts import Action, PayoffMatrix, Reduction

def best_responses(matrix: PayoffMatrix, player: int, opponent_action: Action) -> tuple[Action, ...]:
    raise NotImplementedError("M2: implement best responses")

def reduce_game(matrix: PayoffMatrix) -> Reduction:
    raise NotImplementedError("M2: implement IESDS and deletion trace")

def scores(q: float, b: float, k: float) -> tuple[float, float]:
    raise NotImplementedError("M2: implement expected A/B scores")
