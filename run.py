"""M5: reproduce the six-policy experiment using the production modules."""
import argparse
import csv
from math import isclose
from pathlib import Path
from random import Random

import agents
import equilibria
import metrics
import responses
import warehouse
from contracts import AgentState, Policy, RoundRecord

ROOT = Path(__file__).resolve().parent
POLICIES = metrics.POLICIES
TOTAL_ROUNDS = warehouse.TOTAL_ROUNDS


def run(policy: Policy, seed: int) -> list[RoundRecord]:
    """One independent 300-round run; both decisions use pre-round states."""
    if policy not in POLICIES:
        raise ValueError(f"Unknown policy: {policy}")
    if isinstance(seed, bool) or not isinstance(seed, int) or seed < 0:
        raise ValueError("seed must be a nonnegative integer")
    rng = Random(seed)
    s1, s2 = AgentState(1), AgentState(2)
    rows = []
    for t in range(1, TOTAL_ROUNDS + 1):
        phase, b, k = warehouse.phase_for(t, policy)
        d1 = (rng.random(), rng.random(), rng.random())
        d2 = (rng.random(), rng.random(), rng.random())
        x = agents.choose(s1, policy, b, k, d1)
        y = agents.choose(s2, policy, b, k, d2)
        r1, r2, jobs, duplicate = warehouse.resolve(x, y, b, k)
        rows.append(RoundRecord(policy=policy, seed=seed, t=t, phase=phase,
                                b=b, k=k, q1=s1.q, q2=s2.q, x=x, y=y,
                                r1=r1, r2=r2, jobs=jobs, duplicate=duplicate))
        s1, s2 = agents.update(s1, x, y), agents.update(s2, y, x)
    return rows


def validate_model() -> None:
    """Check that the policy assumptions agree with M1, M2 and M3."""
    for b, k, survivors, pure, p in (
        (6, 0, ("A", "B"), {("A", "B"), ("B", "A")}, 7 / 11),
        (22, 0, ("B",), {("B", "B")}, None),
        (22, 2, ("A", "B"), {("A", "B"), ("B", "A")}, 1 / 19),
    ):
        matrix = warehouse.matrix(b, k)
        reduction = responses.reduce_game(matrix)
        solution = equilibria.solve(matrix)
        if reduction.r1 != survivors or reduction.r2 != survivors:
            raise RuntimeError(f"Unexpected reduced strategies for b={b}, k={k}")
        if set(solution.pure) != pure:
            raise RuntimeError(f"Unexpected pure equilibria for b={b}, k={k}")
        if p is None:
            if solution.mixed is not None:
                raise RuntimeError("Rush equilibrium must be pure")
        elif solution.mixed is None or not all(isclose(q, p) for q in solution.mixed):
            raise RuntimeError(f"Unexpected mixed equilibrium for b={b}, k={k}")
    if not isclose(agents.NASH_A_THRESHOLD, 7 / 11):
        raise RuntimeError("M4 Nash threshold disagrees with M3")


def validate_batch(rows: list[RoundRecord], seeds: int) -> None:
    """Reject incomplete traces, timing errors and invalid payoff accounting."""
    indexed = {(r["policy"], r["seed"], r["t"]): r for r in rows}
    if len(rows) != len(POLICIES) * seeds * TOTAL_ROUNDS or len(indexed) != len(rows):
        raise ValueError("Wrong row count or duplicate round")
    for policy in POLICIES:
        for seed in range(seeds):
            q1 = q2 = 0.5
            for t in range(1, TOTAL_ROUNDS + 1):
                row = indexed[policy, seed, t]
                if (row["phase"], row["b"], row["k"]) != warehouse.phase_for(t, policy):
                    raise ValueError("Incorrect phase or reward")
                x, y = row["x"], row["y"]
                if x not in ("A", "B") or y not in ("A", "B"):
                    raise ValueError("Unexpected action for these six policies")
                if (row["r1"], row["r2"], row["jobs"], row["duplicate"]) != warehouse.resolve(
                    x, y, row["b"], row["k"]
                ):
                    raise ValueError("Incorrect resolution")
                if not (isclose(row["q1"], q1, abs_tol=1e-12) and
                        isclose(row["q2"], q2, abs_tol=1e-12)):
                    raise ValueError("Belief must be logged before update")
                q1 = 0.8 * q1 + 0.2 * (y == "A")
                q2 = 0.8 * q2 + 0.2 * (x == "A")
                if policy == "split" and (x, y) != ("A", "B"):
                    raise ValueError("Coordinated reference must split")
                if policy == "transfer" and t <= 100:
                    baseline = indexed["adaptive", seed, t]
                    if any(row[key] != baseline[key] for key in row if key != "policy"):
                        raise ValueError("Matched policies must agree before the intervention")


def run_batch(seeds: int = 30) -> list[RoundRecord]:
    if isinstance(seeds, bool) or not isinstance(seeds, int) or seeds < 1:
        raise ValueError("seeds must be a positive integer")
    validate_model()
    rows = [r for policy in POLICIES for seed in range(seeds)
            for r in run(policy, seed)]
    validate_batch(rows, seeds)
    return rows


def write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        raise ValueError("Cannot infer CSV fields from empty results")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def plot_throughput(summary: list[dict], path: Path) -> bool:
    """Optional figure: seed-level mean plus/minus one sample SD."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib not installed; CSV results are complete, figure skipped.")
        return False
    colors = ["#64748b", "#60a5fa", "#818cf8", "#f59e0b", "#0d9488", "#334155"]
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.9), sharey=True)
    lookup = {(r["policy"], r["phase"]): r for r in summary}
    for ax, phase in zip(axes, metrics.PHASES):
        group = [lookup[p, phase] for p in POLICIES]
        means = [r["throughput_mean"] for r in group]
        errors = [r["throughput_sd"] or 0 for r in group]
        ax.bar(range(len(POLICIES)), means, yerr=errors, color=colors,
               capsize=3, error_kw={"linewidth": 1}, width=.72)
        ax.axhline(2, linestyle="--", color="#475569", linewidth=1)
        ax.set_title(phase.title(), weight="bold")
        ax.set_xticks(range(len(POLICIES)), POLICIES, rotation=45, ha="right")
        ax.grid(axis="y", alpha=.2)
        ax.set_axisbelow(True)
        ax.set_ylim(0, 2.2)
        for i, value in enumerate(means):
            ax.text(i, value / 2, f"{value:.2f}", ha="center", va="center",
                    color="white" if i != 1 else "#172554", weight="bold", fontsize=9)
    axes[0].set_ylabel("Completed jobs per round")
    fig.suptitle("PickWise | Mean throughput by phase and policy", weight="bold")
    fig.text(.5, .015, f'{summary[0]["runs"]} seeds per policy | Error bars: +/- 1 sample SD of seed means | split = coordinated reference; dashed line = capacity',
             ha="center", fontsize=10)
    fig.tight_layout(rect=(0, .075, 1, .94))
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=160)
    plt.close(fig)
    return True


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, default=30)
    parser.add_argument("--rounds", type=int, choices=[TOTAL_ROUNDS], default=TOTAL_ROUNDS)
    parser.add_argument("--output", type=Path, default=ROOT / "results")
    parser.add_argument("--no-figure", action="store_true")
    args = parser.parse_args()
    if args.seeds < 1:
        parser.error("--seeds must be positive")
    rows = run_batch(args.seeds)
    write_csv(args.output / "rounds.csv", rows)
    seed_summary = metrics.summarize(rows)
    summary = metrics.aggregate(seed_summary)
    pairs = metrics.paired_rush(seed_summary)
    paired_stats = metrics.paired_summary(pairs)
    for name, data in (
        ("seed_summary.csv", seed_summary),
        ("summary.csv", summary), ("paired_rush.csv", pairs),
        ("paired_summary.csv", [paired_stats]),
    ):
        write_csv(args.output / name, data)
    if not args.no_figure:
        plot_throughput(summary, ROOT / "figures" / "m5_throughput.png")
    print(f"Validated {len(rows):,} rounds across {len(POLICIES)} policies and {args.seeds} seeds.")
    print("Rush policy       jobs/round   duplicate %   team payoff")
    for row in summary:
        if row["phase"] == "rush":
            print(f'{row["policy"]:14} {row["throughput_mean"]:10.4f} {row["duplicate_rate_mean"]:13.2f} {row["team_payoff_mean"]:13.3f}')
    print(f'Paired improvement: {paired_stats["mean_difference"]:.4f} jobs/round; '
          f'{paired_stats["positive"]}/{paired_stats["pairs"]} positive.')
    print(f"CSV results: {args.output.resolve()}")


if __name__ == "__main__":
    main()
