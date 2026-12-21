"""M3: Pure/mixed Nash equilibria and observed sequential choice."""
from contracts import Action, PayoffMatrix, EquilibriumResult

def solve(matrix: PayoffMatrix) -> EquilibriumResult:
    raise NotImplementedError("M3: implement equilibrium solver")

def observed_normal(matrix: PayoffMatrix) -> tuple[Action, dict[Action, Action]]:
    raise NotImplementedError("M3: implement observed normal game")
