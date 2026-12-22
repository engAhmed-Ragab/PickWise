# M5 - Experiments and performance

## Experimental setup

The full production simulation integrates the warehouse resolver (M1), best-response
scores and strict dominance (M2), equilibrium solver (M3), and private policies
and updates (M4). The runner validates the reduced action sets, pure equilibria,
and mixed probabilities against the three posted payoff matrices before a batch.
Each round posts two new order opportunities, not a physical path or backlog.

Six policies are evaluated with seeds 0-29 and 300 rounds per seed: 100 normal
(A=8, B=6), 100 rush (A=8, B=22), and 100 recovery (A=8, B=6). Transfer uses
k=2 during rush only, on successful splits; all other conditions use k=0.
Greedy chooses the higher posted value; uniform samples A/B equally; Nash
samples the normal mixed equilibrium and plays B in rush; adaptive uses
belief-based best responses with inertia and exploration; transfer changes only
adaptive's payoff incentives; split assigns R1=A, R2=B and is a centralized
coordinated reference, not a decentralized policy.

Each policy/seed starts with separate beliefs q1=q2=0.5 and previous A.
Six random draws per round are consumed in the same order (R1 u/v/w, R2 u/v/w),
including deterministic policies. Both robots decide from the old states;
rewards and pre-update beliefs are logged before updating either robot.
The states persist across phase boundaries. This common-random-numbers design
permits a paired comparison of adaptive and transfer under the same realization.

## Metrics

For each policy/seed/phase, throughput = sum(jobs)/rounds, duplicate rate =
100*sum(duplicate)/rounds, team payoff = mean(r1+r2), and reward gap =
abs(mean(r1)-mean(r2)). Recovery time counts rounds from 201 through the end
of the first consecutive 10-round window with at least 18 completed jobs.
Unrecovered runs are counted separately and excluded from the conditional
recovery-time mean. We report the cross-seed mean and sample standard
deviation (n-1) of each seed-level quantity. This is not a confidence interval
and does not treat correlated consecutive rounds as independent replicates.

## Measured results

Each cell in the throughput table contains mean +/- sample SD (jobs/round),
computed over 30 independent seeds, each with 100 rounds in that phase.

| Policy | Normal | Rush | Recovery |
|---|---:|---:|---:|
| Greedy | 1.000 +/- 0.000 | 1.000 +/- 0.000 | 1.000 +/- 0.000 |
| Uniform | 1.486 +/- 0.053 | 1.494 +/- 0.057 | 1.505 +/- 0.038 |
| Nash | 1.451 +/- 0.060 | 1.000 +/- 0.000 | 1.473 +/- 0.049 |
| Adaptive | 1.895 +/- 0.052 | 1.069 +/- 0.038 | 1.890 +/- 0.044 |
| Transfer | 1.895 +/- 0.052 | 1.820 +/- 0.102 | 1.926 +/- 0.041 |
| Split (coordinated reference) | 2.000 +/- 0.000 | 2.000 +/- 0.000 | 2.000 +/- 0.000 |

![Throughput by policy and phase](../figures/m5_throughput.png)

Rush comparison (30 seeds; mean +/- sample SD):

| Policy | Duplicate rate (%) | Team payoff (points/round) | Reward gap (points/round) |
|---|---:|---:|---:|
| Greedy | 100.00 +/- 0.00 | 18.000 +/- 0.000 | 0.000 +/- 0.000 |
| Uniform | 50.57 +/- 5.65 | 20.493 +/- 1.087 | 0.714 +/- 0.602 |
| Nash | 100.00 +/- 0.00 | 18.000 +/- 0.000 | 0.000 +/- 0.000 |
| Adaptive | 93.10 +/- 3.77 | 18.795 +/- 0.430 | 0.546 +/- 0.439 |
| Transfer | 18.03 +/- 10.22 | 27.556 +/- 1.425 | 7.610 +/- 1.970 |
| Split (coordinated reference) | 0.00 +/- 0.00 | 30.000 +/- 0.000 | 14.000 +/- 0.000 |

Transfer gains 0.7507 jobs/round over adaptive during rush (about 70.2%
relative improvement); duplicate rate falls by 75.07 percentage points,
and team payoff rises by 8.761 points/round. The paired difference is
0.7507 +/- 0.1185 jobs/round, ranges from 0.50 to 0.94, with 30 positive,
0 zero and 0 negative differences. The first 100 rounds match exactly
between both policies for each seed, confirming the intervention timing.

However, transfer raises the rush reward gap from 0.546 to 7.610 points/round.
More efficient task allocation is not necessarily fairer; repeated B/B is
inefficient but gives the robots equal rewards. A fixed split achieves the
maximum throughput but also creates the largest rush reward gap because R2
always receives the higher-value order. As none of the six policies chooses W,
the duplicate rate and throughput are mathematically linked; they are not
independent evidence of improvement.

## Recovery

| Policy | Recovered / 30 | Never recovered / 30 | Conditional recovery time (rounds, mean +/- SD) |
|---|---:|---:|---:|
| Greedy | 0 | 30 | N/A |
| Uniform | 25 | 5 | 47.32 +/- 22.75 |
| Nash | 23 | 7 | 49.65 +/- 22.84 |
| Adaptive | 30 | 0 | 14.30 +/- 2.79 |
| Transfer | 30 | 0 | 11.07 +/- 3.22 |
| Split (coordinated reference) | 30 | 0 | 10.00 +/- 0.00 |

The transfer policy recovers about 3.23 rounds sooner on average than
adaptive; the intervention is already off then, so persistence reflects
the agents' carried memory. This first-window criterion does not mean a
policy maintains the target in every remaining window.

## Validation and reproduction

Run from the repository root (Python 3.12 tested):

    python -m unittest discover -s tests -v
    python run.py --seeds 30 --rounds 300

The simulation and CSV outputs need only the standard library. Matplotlib
(3.9.4 used for the delivered figure) is optional for regenerating plots.
Use --no-figure to skip plotting, or install matplotlib to regenerate it.

All 76 discovered tests pass, with no skips. The integration checks cover
54,000 unique round keys, 540 seed-phase summaries, 18 policy-phase summary
rows, 30 matched rush differences, phase boundaries, fixed split (2 jobs, 0
duplicates, 30 rush points), known A/A and A/B metrics, reproducible independent
draws, pre-update beliefs, and 30 exactly matched normal trajectories.
The complete trace's (t, jobs, duplicate, team payoff) values match all 54,000
records of the independently supplied reduced A/B pilot. The pilot was used
only for regression checking; production results call the team modules and
include each individual reward and belief.

Output files:

- results/rounds.csv: 54,000 raw records, exact shared schema.
- results/seed_summary.csv: 540 per-seed/phase metric records.
- results/summary.csv: 18 aggregate records with means, sample SDs and counts.
- results/paired_rush.csv: adaptive and transfer throughput and their difference
  for each paired seed.
- results/paired_summary.csv: complete paired effect summary.
- figures/m5_throughput.png: comparison chart with sample-SD error bars.

## Interpretation and scope

The intervention shifts successful rush splits from (8,22) to (10,20), keeping
total reward unchanged while making the A response more attractive when the
opponent is likely to choose B. Unadjusted rush B strictly dominates A and
B/B is the only equilibrium; adjusted rush allows A/B and B/A as pure
equilibria. The observed adaptive outcome is not a guarantee of equilibrium
and does not sample the adjusted mixed equilibrium (1/19, 1/19).

Results are conditional on the synthetic reward values, two agents, fixed
schedule, learning parameters and 30 seeds. They support improved decentralized
allocation in this simulation, not a claim about travel distance, physical
robot collisions, service times or real warehouse deployment. A clean team
checkout of the final merged repository remains the last integration handoff.
