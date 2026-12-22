"""M5: aggregate by seed before computing cross-seed variability."""
from collections import defaultdict
from statistics import mean, stdev
from typing import get_args

from contracts import Policy, RoundRecord

POLICIES = get_args(Policy)
PHASES = ("normal", "rush", "recovery")
METRICS = ("throughput", "duplicate_rate", "team_payoff", "reward_gap")


def _sample_sd(values):
    return stdev(values) if len(values) > 1 else None


def recovery_time(rows: list[RoundRecord]) -> int | None:
    """Rounds from 201 through first 10-round window with at least 18 jobs."""
    ordered = sorted((r for r in rows if r["phase"] == "recovery"),
                     key=lambda r: r["t"])
    for end in range(9, len(ordered)):
        window = ordered[end-9:end+1]
        if (window[-1]["t"] - window[0]["t"] == 9
                and sum(r["jobs"] for r in window) >= 18):
            return window[-1]["t"] - 200
    return None


def summarize(rows: list[RoundRecord]) -> list[dict]:
    """One summary per (policy, seed, phase); also supports small fixtures."""
    groups = defaultdict(list)
    seen = set()
    for row in rows:
        key = (row["policy"], row["seed"], row["t"])
        if key in seen:
            raise ValueError(f"Duplicate round key: {key}")
        seen.add(key)
        if row["policy"] not in POLICIES or row["phase"] not in PHASES:
            raise ValueError("Unknown policy or phase")
        groups[row["policy"], row["seed"], row["phase"]].append(row)
    summaries = []
    for (policy, seed, phase), group in sorted(
        groups.items(), key=lambda item: (POLICIES.index(item[0][0]),
                                          item[0][1], PHASES.index(item[0][2]))
    ):
        summaries.append({
            "policy": policy, "seed": seed, "phase": phase, "rounds": len(group),
            "throughput": mean(r["jobs"] for r in group),
            "duplicate_rate": 100 * mean(r["duplicate"] for r in group),
            "team_payoff": mean(r["r1"] + r["r2"] for r in group),
            "reward_gap": abs(mean(r["r1"] for r in group)
                              - mean(r["r2"] for r in group)),
            "recovery_time": recovery_time(group) if phase == "recovery" else None,
        })
    return summaries


def aggregate(seed_summaries: list[dict]) -> list[dict]:
    """Mean and sample SD of seed means, not the individual round observations."""
    groups = defaultdict(list)
    seen = set()
    for row in seed_summaries:
        key = (row["policy"], row["seed"], row["phase"])
        if key in seen:
            raise ValueError(f"Duplicate seed-phase key: {key}")
        seen.add(key)
        groups[row["policy"], row["phase"]].append(row)
    output = []
    for policy in POLICIES:
        for phase in PHASES:
            group = groups.get((policy, phase))
            if not group:
                continue
            row = {"policy": policy, "phase": phase, "runs": len(group),
                   "rounds": sum(r["rounds"] for r in group)}
            for metric in METRICS:
                values = [r[metric] for r in group]
                row[f"{metric}_mean"] = mean(values)
                row[f"{metric}_sd"] = _sample_sd(values)
            recovered = [r["recovery_time"] for r in group
                         if r["recovery_time"] is not None]
            row.update({
                "recovered_runs": len(recovered) if phase == "recovery" else None,
                "unrecovered_runs": len(group)-len(recovered) if phase == "recovery" else None,
                "recovery_time_mean": mean(recovered) if recovered else None,
                "recovery_time_sd": _sample_sd(recovered),
            })
            output.append(row)
    return output


def paired_rush(seed_summaries: list[dict]) -> list[dict]:
    """Transfer minus adaptive throughput for each matched rush-phase seed."""
    groups = {"adaptive": {}, "transfer": {}}
    for r in seed_summaries:
        if r["phase"] == "rush" and r["policy"] in groups:
            group = groups[r["policy"]]
            if r["seed"] in group:
                raise ValueError("Duplicate paired seed")
            group[r["seed"]] = r["throughput"]
    if groups["adaptive"].keys() != groups["transfer"].keys():
        raise ValueError("Adaptive and transfer must have the same rush seeds")
    return [{"seed": seed, "adaptive_throughput": a,
             "transfer_throughput": groups["transfer"][seed],
             "difference": groups["transfer"][seed] - a}
            for seed, a in sorted(groups["adaptive"].items())]


def paired_summary(pairs: list[dict]) -> dict:
    """Count every matched difference, including zero and adverse results."""
    values = [r["difference"] for r in pairs]
    if not values:
        raise ValueError("No matched pairs")
    return {"pairs": len(values), "mean_difference": mean(values),
            "sample_sd": _sample_sd(values), "min_difference": min(values),
            "max_difference": max(values), "positive": sum(v > 0 for v in values),
            "zero": sum(v == 0 for v in values), "negative": sum(v < 0 for v in values)}
