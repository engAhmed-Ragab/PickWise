"""M1: Deterministic warehouse environment and normal-form game model."""
from math import isfinite
from typing import get_args

from contracts import ACTIONS, Action, PayoffMatrix, Policy, Resolution

A_VALUE = 8.0
NORMAL_B_VALUE = 6.0
RUSH_B_VALUE = 22.0
DUPLICATE_COST_PER_ROBOT = 2.0
RUSH_TRANSFER = 2.0
TOTAL_ROUNDS = 300
POLICIES = get_args(Policy)


def _validate_rewards(b: float, k: float) -> None:
    """The order value must be finite and a transfer cannot exceed it."""
    for name, value in (("b", b), ("k", k)):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"{name} must be a finite number")
        if not isfinite(value):
            raise ValueError(f"{name} must be a finite number")
    if b < 0:
        raise ValueError("b must be non-negative")
    if not 0 <= k <= b:
        raise ValueError("k must satisfy 0 <= k <= b")


def resolve(x: Action, y: Action, b: float, k: float) -> Resolution:
    """Return (R1 reward, R2 reward, distinct jobs completed, duplicate).

    x is Robot 1's action; y is Robot 2's action. Both are committed
    before this function is called. W means wait. No state or RNG is used.
    """
    if x not in ACTIONS or y not in ACTIONS:
        raise ValueError("Both actions must be A, B or W")
    _validate_rewards(b, k)
    values = {"A": A_VALUE, "B": float(b), "W": 0.0}

    # No work or a single claimant. Transfers apply only to a split.
    if x == "W" or y == "W":
        jobs = int(x != "W") + int(y != "W")
        return values[x], values[y], jobs, 0

    # Duplicate claims split one reward and each incur a handling cost.
    if x == y:
        reward = values[x] / 2 - DUPLICATE_COST_PER_ROBOT
        return reward, reward, 1, 1

    # Different orders: both are completed; transfer k from B to A.
    split_rewards = {"A": A_VALUE + k, "B": float(b) - k}
    return split_rewards[x], split_rewards[y], 2, 0


def matrix(b: float, k: float) -> PayoffMatrix:
    """Generate all nine payoff pairs in A, B, W row/column order."""
    return {
        (x, y): resolve(x, y, b, k)[:2]
        for x in ACTIONS
        for y in ACTIONS
    }


def phase_for(t: int, policy: Policy) -> tuple[str, float, float]:
    """Return (phase, B value, transfer); t is a one-based round index."""
    if isinstance(t, bool) or not isinstance(t, int) or not 1 <= t <= TOTAL_ROUNDS:
        raise ValueError("Round must be an integer from 1 to 300")
    if policy not in POLICIES:
        raise ValueError(f"Unknown policy: {policy}")
    if t <= 100:
        return "normal", NORMAL_B_VALUE, 0.0
    if t <= 200:
        k = RUSH_TRANSFER if policy == "transfer" else 0.0
        return "rush", RUSH_B_VALUE, k
    return "recovery", NORMAL_B_VALUE, 0.0


def _print_matrix(label: str, b: float, k: float) -> None:
    """Optional local demonstration; unused by consumers of the module."""
    payoffs = matrix(b, k)
    print(f"\n{label} (B={b:g}, k={k:g})")
    print(f"{'R1 / R2':<10}" + "".join(f"{a:>15}" for a in ACTIONS))
    for x in ACTIONS:
        cells = []
        for y in ACTIONS:
            r1, r2 = payoffs[x, y]
            cells.append(f"({r1:g}, {r2:g})")
        print(f"{x:<10}" + "".join(f"{cell:>15}" for cell in cells))


if __name__ == "__main__":
    _print_matrix("NORMAL / RECOVERY", NORMAL_B_VALUE, 0)
    _print_matrix("RUSH", RUSH_B_VALUE, 0)
    _print_matrix("ADJUSTED RUSH", RUSH_B_VALUE, RUSH_TRANSFER)
    print("\nResolution: (R1 reward, R2 reward, completed jobs, duplicate)")
    print("Rush B/B:", resolve("B", "B", RUSH_B_VALUE, 0))
    print("Adjusted rush A/B:", resolve("A", "B", RUSH_B_VALUE, RUSH_TRANSFER))
