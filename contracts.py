"""Shared data shapes. Coordinate any interface changes with consumers."""
from dataclasses import dataclass
from typing import Literal, TypedDict

Action = Literal["A", "B", "W"]
ACTIONS: tuple[Action, ...] = ("A", "B", "W")
Policy = Literal["greedy", "uniform", "nash", "adaptive", "transfer", "split"]
PayoffMatrix = dict[tuple[Action, Action], tuple[float, float]]
Resolution = tuple[float, float, int, int]
Draws = tuple[float, float, float]

@dataclass(frozen=True)
class Deletion:
    player: int
    removed: Action
    dominator: Action

@dataclass
class Reduction:
    r1: tuple[Action, ...]
    r2: tuple[Action, ...]
    log: list[Deletion]

@dataclass
class EquilibriumResult:
    pure: list[tuple[Action, Action]]
    mixed: tuple[float, float] | None

@dataclass(frozen=True)
class AgentState:
    robot_id: int
    q: float = 0.5
    previous: Action = "A"

class RoundRecord(TypedDict):
    policy: Policy
    seed: int
    t: int
    phase: str
    b: float
    k: float
    q1: float
    q2: float
    x: Action
    y: Action
    r1: float
    r2: float
    jobs: int
    duplicate: int
