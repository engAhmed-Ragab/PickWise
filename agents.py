"""M4: Policies and private belief updates.

Each robot keeps its own ``AgentState`` (belief ``q`` that the opponent picks
A, plus its previous action). ``choose`` is a pure function of that old state,
the posted reward parameters and the three supplied random draws
``(u, v, w)``; it never mutates state and never draws randomness itself.

Policies (handbook p.14)
------------------------
greedy    B if the posted B value exceeds A's value (8), else A (tie -> A).
uniform   A with probability 0.5 from ``u``, otherwise B.
nash      Rush (``b > 8``): B. Otherwise A iff ``u < 7/11``, else B.
adaptive  Best expected score from ``responses.scores`` (tie -> A),
          then inertia (``v < 0.35`` keeps ``previous``), then
          exploration (``w < 0.04`` replaces the proposal with a uniform
          draw from ``u``). No policy ever emits W.
transfer  Same adaptive path; M1 supplies ``k = 2`` only for rush splits,
          so the reward change enters through ``responses.scores``.
split     Robot 1 is assigned A, robot 2 is assigned B.

Edge case: ``update`` accepts every legal action, including W, so a state
may carry ``previous == "W"``. W is never a selectable policy action, so
adaptive inertia ignores ``previous == "W"`` and keeps the score-based best
response instead; ``explain`` reports ``inertia=False`` and records why.

Expected scores come exclusively from ``responses.scores(q, b, k)``.

The optional ``python agents.py`` entry point regenerates
``report/m4_agent_trace.csv`` and ``figures/m4_adaptation.png``. Plotting
lazily imports matplotlib; it is an optional plotting dependency and is not
required to import ``agents`` or run the simulation/tests.
"""
from __future__ import annotations

import csv
from dataclasses import replace
from math import isfinite
from pathlib import Path
from random import Random
from typing import TypedDict, get_args

from contracts import ACTIONS, Action, AgentState, Draws, Policy
from responses import scores
from warehouse import A_VALUE, phase_for

POLICIES: tuple[str, ...] = get_args(Policy)
NASH_A_THRESHOLD = 7 / 11
INERTIA_RATE = 0.35
EXPLORATION_RATE = 0.04

TRACE_POLICY: Policy = "transfer"
TRACE_SEED = 0
TRACE_ROBOT = 1
TRACE_FIRST = 95
TRACE_LAST = 109

TRACE_COLUMNS: tuple[str, ...] = (
    "policy",
    "seed",
    "robot_id",
    "t",
    "phase",
    "b",
    "k",
    "q",
    "expected_a",
    "expected_b",
    "best_response",
    "inertia",
    "exploration",
    "action",
    "reason",
)

_TRACE_CSV = Path(__file__).resolve().parent / "report" / "m4_agent_trace.csv"
_TRACE_FIGURE = Path(__file__).resolve().parent / "figures" / "m4_adaptation.png"


class Explanation(TypedDict):
    """Diagnostic view of one decision; ``choose`` returns only ``action``."""

    policy: Policy
    q: float
    scores: tuple[float, float] | None
    best_response: Action | None
    inertia: bool
    exploration: bool
    action: Action
    reason: str


def _is_real(value: object) -> bool:
    """True for finite int/float values that are not booleans."""
    return (
        not isinstance(value, bool)
        and isinstance(value, (int, float))
        and isfinite(value)
    )


def _validate_rewards(b: float, k: float) -> None:
    """Mirror M1's documented reward constraints: real, b >= 0, 0 <= k <= b."""
    for name, value in (("b", b), ("k", k)):
        if not _is_real(value):
            raise ValueError(f"{name} must be a finite number")
    if b < 0:
        raise ValueError("b must be non-negative")
    if not 0 <= k <= b:
        raise ValueError("k must satisfy 0 <= k <= b")


def _validate_draws(draws: Draws) -> tuple[float, float, float]:
    """Return (u, v, w); require three finite numbers in [0, 1)."""
    if not isinstance(draws, (tuple, list)) or len(draws) != 3:
        raise ValueError("draws must be three numbers (u, v, w)")
    for value in draws:
        if not _is_real(value):
            raise ValueError("draws must be finite numbers")
        if not 0 <= value < 1:
            raise ValueError("draws must lie in [0, 1)")
    u, v, w = draws
    return float(u), float(v), float(w)


def _validate(
    state: AgentState,
    policy: Policy,
    b: float,
    k: float,
    draws: Draws,
) -> tuple[float, float, float]:
    """Validate every input against the shared contract and return the draws."""
    if not isinstance(state, AgentState):
        raise ValueError("state must be an AgentState")
    if isinstance(state.robot_id, bool) or state.robot_id not in (1, 2):
        raise ValueError("robot_id must be 1 or 2")
    if not _is_real(state.q) or not 0 <= state.q <= 1:
        raise ValueError("q must be between 0 and 1")
    if state.previous not in ACTIONS:
        raise ValueError("previous must be A, B or W")
    if policy not in POLICIES:
        raise ValueError(f"Unknown policy: {policy}")
    _validate_rewards(b, k)
    return _validate_draws(draws)


def _explanation(
    policy: Policy,
    state: AgentState,
    score_pair: tuple[float, float] | None,
    best: Action | None,
    inertia: bool,
    exploration: bool,
    action: Action,
    reason: str,
) -> Explanation:
    return Explanation(
        policy=policy,
        q=state.q,
        scores=score_pair,
        best_response=best,
        inertia=inertia,
        exploration=exploration,
        action=action,
        reason=reason,
    )


def _decide(
    state: AgentState,
    policy: Policy,
    b: float,
    k: float,
    draws: Draws,
) -> Explanation:
    """Single decision core shared by ``choose`` and ``explain``."""
    u, v, w = _validate(state, policy, b, k, draws)

    if policy == "greedy":
        if b > A_VALUE:
            action: Action = "B"
            reason = f"greedy: B value {b:g} exceeds A value {A_VALUE:g}"
        else:
            action = "A"
            reason = f"greedy: A value {A_VALUE:g} >= B value {b:g} (tie favours A)"
        return _explanation(policy, state, None, None, False, False, action, reason)

    if policy == "uniform":
        action = "A" if u < 0.5 else "B"
        relation = "<" if u < 0.5 else ">="
        reason = f"uniform: u={u:.3f} {relation} 0.5 selects {action}"
        return _explanation(policy, state, None, None, False, False, action, reason)

    if policy == "nash":
        if b > A_VALUE:
            action = "B"
            reason = f"nash: rush (b={b:g} > {A_VALUE:g}) uses pure B/B equilibrium"
        else:
            action = "A" if u < NASH_A_THRESHOLD else "B"
            relation = "<" if u < NASH_A_THRESHOLD else ">="
            reason = (
                f"nash: u={u:.3f} {relation} 7/11 ({NASH_A_THRESHOLD:.3f}) "
                f"selects {action}"
            )
        return _explanation(policy, state, None, None, False, False, action, reason)

    if policy == "split":
        action = "A" if state.robot_id == 1 else "B"
        reason = f"split: robot {state.robot_id} is assigned {action}"
        return _explanation(policy, state, None, None, False, False, action, reason)

    # adaptive and transfer share this path; transfer differs only via k.
    ea, eb = scores(state.q, b, k)
    best: Action = "B" if eb > ea else "A"
    tie = "; exact tie favours A" if ea == eb else ""
    base = (
        f"{policy}: q={state.q:.3f}, b={b:g}, k={k:g}: "
        f"E_A={ea:.3f}, E_B={eb:.3f}; best response {best}{tie}"
    )
    notes: list[str] = []

    proposed = best
    inertia = False
    if v < INERTIA_RATE:
        if state.previous == "W":
            # W is a legal stored action but never a selectable policy action.
            notes.append(
                f"inertia requested (v={v:.3f} < {INERTIA_RATE}) but previous W "
                f"is not selectable; keeping best response {best}"
            )
        else:
            proposed = state.previous
            inertia = True
            notes.append(
                f"inertia retained previous {state.previous} "
                f"(v={v:.3f} < {INERTIA_RATE})"
            )

    exploration = False
    if w < EXPLORATION_RATE:
        action = "A" if u < 0.5 else "B"
        exploration = True
        notes.append(
            f"exploration override (w={w:.3f} < {EXPLORATION_RATE}) "
            f"drew u={u:.3f} -> {action}"
        )
    else:
        action = proposed

    reason = "; ".join([base, *notes])
    return _explanation(
        policy, state, (ea, eb), best, inertia, exploration, action, reason
    )


def choose(
    state: AgentState,
    policy: Policy,
    b: float,
    k: float,
    draws: Draws,
) -> Action:
    """Return the action chosen from the pre-round state ``state``."""
    return _decide(state, policy, b, k, draws)["action"]


def explain(
    state: AgentState,
    policy: Policy,
    b: float,
    k: float,
    draws: Draws,
) -> Explanation:
    """Return the full decision record for ``choose`` with the same inputs."""
    return _decide(state, policy, b, k, draws)


def update(state: AgentState, own: Action, other: Action) -> AgentState:
    """Return the new state after observing both committed actions."""
    if not isinstance(state, AgentState):
        raise ValueError("state must be an AgentState")
    if own not in ACTIONS:
        raise ValueError("own must be A, B or W")
    if other not in ACTIONS:
        raise ValueError("other must be A, B or W")
    return replace(
        state,
        q=0.8 * state.q + 0.2 * (other == "A"),
        previous=own,
    )


def _build_trace(
    policy: Policy = TRACE_POLICY,
    seed: int = TRACE_SEED,
    robot_id: int = TRACE_ROBOT,
    first: int = TRACE_FIRST,
    last: int = TRACE_LAST,
) -> list[dict[str, object]]:
    """Replay the schedule and return pre-update rows for rounds ``first..last``.

    Draw order matches the reference pilot (pilot.py) and handbook pp. 15-16:
    every round consumes ``u, v, w`` for robot 1 then for robot 2, for every
    policy, even when a draw is unused. Both actions are chosen from the
    old states before either state is updated. ``q`` is logged before update.
    """
    rng = Random(seed)
    states = {1: AgentState(1), 2: AgentState(2)}
    rows: list[dict[str, object]] = []

    for t in range(1, last + 1):
        phase, b, k = phase_for(t, policy)
        # Three draws per robot per round: R1 (u, v, w) then R2 (u, v, w).
        draws = {rid: (rng.random(), rng.random(), rng.random()) for rid in (1, 2)}
        # Both robots decide from the pre-round states, before any update.
        actions = {
            rid: choose(states[rid], policy, b, k, draws[rid]) for rid in (1, 2)
        }
        if first <= t <= last:
            info = explain(states[robot_id], policy, b, k, draws[robot_id])
            if info["action"] != actions[robot_id]:
                raise AssertionError("choose and explain diverged")
            ea, eb = info["scores"]  # adaptive/transfer always populate scores
            rows.append(
                {
                    "policy": policy,
                    "seed": seed,
                    "robot_id": robot_id,
                    "t": t,
                    "phase": phase,
                    "b": b,
                    "k": k,
                    "q": info["q"],
                    "expected_a": ea,
                    "expected_b": eb,
                    "best_response": info["best_response"],
                    "inertia": int(info["inertia"]),
                    "exploration": int(info["exploration"]),
                    "action": info["action"],
                    "reason": info["reason"],
                }
            )
        # Only after both actions are committed is either state updated.
        states = {
            1: update(states[1], actions[1], actions[2]),
            2: update(states[2], actions[2], actions[1]),
        }
    return rows


def _write_trace(rows: list[dict[str, object]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=TRACE_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def _plot_trace(rows: list[dict[str, object]], path: Path) -> bool:
    """Plot robot 1's belief with the rush interval marked.

    matplotlib is optional: it is imported only here, never at module load.
    """
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib is not installed; skipped figure generation")
        return False

    rounds = [int(r["t"]) for r in rows]
    beliefs = [float(r["q"]) for r in rows]
    actions = [str(r["action"]) for r in rows]
    rush = [int(r["t"]) for r in rows if r["phase"] == "rush"]

    fig, (full_ax, zoom_ax) = plt.subplots(1, 2, figsize=(11, 4.4))
    rush_span = (min(rush) - 0.5, max(rush) + 0.5) if rush else None

    for ax in (full_ax, zoom_ax):
        if rush_span is not None:
            ax.axvspan(*rush_span, color="tab:orange", alpha=0.18,
                       label="Rush phase (b=22, k=2)")
        ax.plot(rounds, beliefs, marker="o", color="tab:blue", linewidth=1.8,
                label="Robot 1 belief q = P(Robot 2 picks A)")
        ax.set_xlabel("Round t")
        ax.set_xticks(rounds)
        ax.tick_params(axis="x", labelsize=8)
        ax.grid(alpha=0.3)

    full_ax.set_ylabel("Belief q (full probability scale)")
    full_ax.set_ylim(0, 1)
    full_ax.legend(loc="best", fontsize=8)
    full_ax.set_title("Full scale: q stays near 0", fontsize=10)

    for x, y, action in zip(rounds, beliefs, actions):
        zoom_ax.annotate(action, (x, y), textcoords="offset points",
                         xytext=(0, 7), ha="center", fontsize=8)
    zoom_ax.set_ylim(0, max(beliefs) * 1.18)
    zoom_ax.ticklabel_format(axis="y", style="sci", scilimits=(-3, 0))
    zoom_ax.set_title("Zoomed y-axis: q decays toward 0", fontsize=10)

    fig.suptitle(
        "M4 adaptation trace: transfer policy (seed 0, robot 1, rounds 95-109)"
    )
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return True


if __name__ == "__main__":
    trace_rows = _build_trace()
    _write_trace(trace_rows, _TRACE_CSV)
    print(f"Wrote {len(trace_rows)} rows to {_TRACE_CSV}")
    if _plot_trace(trace_rows, _TRACE_FIGURE):
        print(f"Wrote {_TRACE_FIGURE}")
