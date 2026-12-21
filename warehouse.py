"""M1: Warehouse reward rules and normal-form matrices."""
from contracts import Action, Policy, PayoffMatrix, Resolution

def resolve(x: Action, y: Action, b: float, k: float) -> Resolution:
    """Return (R1 reward, R2 reward, distinct jobs, duplicate flag)."""
    raise NotImplementedError("M1: implement resolve")

def matrix(b: float, k: float) -> PayoffMatrix:
    """Return all nine joint-action payoffs in A, B, W order."""
    raise NotImplementedError("M1: implement matrix")

def phase_for(t: int, policy: Policy) -> tuple[str, float, float]:
    """Return (phase name, B value, transfer k)."""
    raise NotImplementedError("M1: implement phase schedule")
