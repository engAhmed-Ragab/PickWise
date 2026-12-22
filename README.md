# PickWise

**Game Theory-Based Intelligent Warehouse Robot Cooperation System**

A reproducible Python simulation of decentralized task allocation between two warehouse robots, with an interactive Streamlit dashboard and an optional animated 2D warehouse navigation simulator.

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Dashboard-Streamlit-FF4B4B?logo=streamlit&logoColor=white)
![Tests](https://img.shields.io/badge/Tests-88%20passing-16803C)
![Experiment](https://img.shields.io/badge/Validated%20rounds-54%2C000-0F766E)

## Overview

Warehouse robots can compete for the same high-value order even when completing different orders would be more efficient for the warehouse. PickWise models this conflict as a repeated, two-player game.

Each robot independently chooses **A**, **B**, or **W** (wait), receives an individual reward, and updates its belief about the other robot. During a rush, order B becomes more valuable. PickWise tests whether transferring two reward points from B to A on a successful split can improve decentralized task allocation without creating additional team reward.

The project connects formal game-theoretic analysis to executable agent policies, reproducible experiments, performance metrics and interactive visualizations.

## Features

- **Warehouse game model:** full payoff matrices, private simultaneous decisions, duplicate-claim costs and a fixed rush/recovery schedule.
- **Game theory analysis:** strict dominance, iterated elimination, best responses, expected payoffs, pure and mixed Nash equilibria, and observed sequential-game analysis.
- **Six agent policies:** Greedy, Uniform, Nash, Adaptive, Transfer and Fixed Split.
- **Reproducible experiments:** 30 matched seeds, 300 rounds per run, individual round logs, phase summaries and paired comparisons.
- **Interactive dashboard:** round replay, agent reasoning, belief updates, policy performance, payoff matrices and an equilibrium explorer.
- **Optional 2D navigation:** animated grid motion, A* path planning, space-time reservation scheduling, obstacle avoidance and independent navigation metrics.

## Game model

Two robots, R1 and R2, choose an action from {A, B, W} in each round. Orders are available anew each round; the maximum throughput is two distinct orders.

| Phase | Rounds | Order A | Order B | Transfer rule (k) |
|---|---:|---:|---:|---:|
| Normal | 1–100 | 8 | 6 | 0 |
| Rush | 101–200 | 8 | 22 | 2 for Transfer only; otherwise 0 |
| Recovery | 201–300 | 8 | 6 | 0 |

Payoff rules:

- Both robots wait: neither earns a reward.
- A single claimant receives the full order value.
- Two robots claiming the same order complete it once; they share its value and each pay a two-point handling cost.
- A successful A/B split completes both orders. With transfer k, A receives 8 + k and B receives b − k; the total remains 8 + b.

For the unadjusted rush, B/B is the unique pure Nash equilibrium and pays (9, 9). A unilateral switch to A pays only 8. With k = 2, the successful split rewards become (10, 20), making A preferable to B when the opponent chooses B. The adjusted game has two pure split equilibria, A/B and B/A.

Waiting is represented in the full game. The six evaluated policies use only A/B after the strategic reduction.

## Policies

| Policy | Decision rule |
|---|---|
| Greedy | Choose the order with the highest posted value, without considering the opponent. |
| Uniform | Randomly choose A or B with equal probability. |
| Nash | Use the normal/recovery mixed equilibrium (P(A) = 7/11) and the pure B action during unadjusted rush. |
| Adaptive | Choose using belief-based expected payoffs, inertia and exploration. |
| Transfer | Use the adaptive decision rule with the two-point split transfer enabled only during rush. |
| Fixed Split | Assign A to R1 and B to R2; a coordinated reference with perfect task separation. |

## Getting started

### Prerequisites

- Python 3.12 recommended (tested with Python 3.12.2).
- Git if cloning the repository.
- The core simulator and tests require only the Python standard library. Dashboard dependencies are separate.

Clone the repository and enter its root:

```bash
git clone https://github.com/engAhmed-Ragab/PickWise.git
cd PickWise
```

You must have access to the repository if it is private.

### 1. Run the Python simulation

```bash
python -m unittest discover -s tests -v
python run.py --seeds 30 --rounds 300 --no-figure
```

The second command executes all six policies with seeds 0–29 and writes the experiment CSV files in `results/`. It reports rush throughput, duplicate rate, team payoff and the paired adaptive/transfer comparison.

Example output from the full production run:

```text
Validated 54,000 rounds across 6 policies and 30 seeds.
Rush policy       jobs/round   duplicate %   team payoff
greedy             1.0000        100.00        18.000
uniform            1.4943         50.57        20.493
nash               1.0000        100.00        18.000
adaptive           1.0690         93.10        18.795
transfer           1.8197         18.03        27.556
split              2.0000          0.00        30.000
Paired improvement: 0.7507 jobs/round; 30/30 positive.
```

Useful additional commands:

```bash
python warehouse.py
python run.py --help
python run.py --seeds 30 --rounds 300 --no-figure --output results/reproduced
```

To regenerate the throughput figure, install the optional plotting dependency:

```bash
python -m pip install matplotlib==3.9.4
python run.py --seeds 30 --rounds 300
```

`pilot.py` is the reduced reference implementation used for regression validation, not the application's main runner. It should not be substituted for `run.py`.

### 2. Launch the interactive dashboard

Install the dashboard dependencies and start Streamlit:

```bash
python -m pip install -r requirements-dashboard.txt
python -m streamlit run dashboard.py
```

Open the Local URL printed by Streamlit, normally [http://localhost:8501](http://localhost:8501). No API keys, cloud services or external datasets are required. Keep the terminal running; stop the server with Ctrl+C.

For an isolated environment, Windows users can instead run the following from the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dashboard.txt
.\.venv\Scripts\python.exe -m streamlit run dashboard.py
```

On macOS/Linux, use `./.venv/bin/python` instead of `.\.venv\Scripts\python.exe`.

## Dashboard walkthrough

| View | What it demonstrates |
|---|---|
| **Live simulation** | Round-by-round game decisions, beliefs, expected payoffs, rewards and the adaptive/transfer comparison. |
| **Warehouse simulator** | Actual A/B assignments replayed through separate, obstacle-aware 2D navigation paths, with manual stepping and animated playback. |
| **Experiment results** | Live batch runs, seed-level variability, phase/policy metrics, paired differences and CSV downloads. |
| **Game theory lab** | Payoff matrices, elimination of dominated actions, Nash equilibria and an interactive expected-payoff explorer. |

### Recommended demonstration

1. Open **Live simulation**, select **Adaptive vs Transfer**, and set seed 0.
2. Click **End normal** (round 100); both policies make the same A/B split.
3. Click **Next** (round 101). Adaptive claims B/B (one job, 18 team points), while Transfer splits A/B (two jobs, 30 team points).
4. Open **Warehouse simulator**, select the same seed and round, then enable **Play navigation animation** to watch the actual task assignments become 2D routes.
5. Open **Experiment results** to validate the improvement across all 30 seeds, rather than relying on one favorable round.
6. Open **Game theory lab** and compare normal, rush and adjusted rush equilibria.

See the [Dashboard Demo Guide](docs/Dashboard_Demo.md) for the detailed walkthrough, navigation assumptions and testing instructions.

## Experimental results

The integrated production implementation evaluated six policies × 30 seeds × 300 rounds, for **54,000 validated records**. Runs are initialized independently, while matched seeds and consistent random draws allow a fair paired comparison of Adaptive and Transfer.

### Rush-phase results

All throughput, duplicate-rate and payoff values are means across the 30 seed-level summaries.

| Policy | Throughput (jobs/round) | Sample SD | Duplicate rate | Team payoff (points/round) |
|---|---:|---:|---:|---:|
| Greedy | 1.0000 | 0.0000 | 100.00% | 18.000 |
| Uniform | 1.4943 | 0.0565 | 50.57% | 20.493 |
| Nash | 1.0000 | 0.0000 | 100.00% | 18.000 |
| Adaptive | 1.0690 | 0.0377 | 93.10% | 18.795 |
| **Transfer** | **1.8197** | 0.1022 | **18.03%** | **27.556** |
| Fixed Split (coordinated reference) | 2.0000 | 0.0000 | 0.00% | 30.000 |

**Transfer versus Adaptive during rush:**

- Mean throughput improvement: **0.7507 jobs/round**, approximately **70.2%** relative to Adaptive.
- Paired sample standard deviation: **0.1185 jobs/round**.
- Duplicate rate reduction: **75.07 percentage points**.
- Positive paired improvements: **30/30 seeds** (range 0.50–0.94 jobs/round).
- Trade-off: mean reward gap increased from **0.546 to 7.610 points/round**. Higher throughput is not necessarily more equitable.

![Throughput by policy and phase with seed-level sample SD error bars](figures/m5_throughput.png)

Fixed Split is a coordinated upper reference, not a decentralized-policy improvement. The transfer mechanism is a working example, not a claim that k = 2 is the optimal incentive or that all individual rounds improve.

### Data outputs

| File | Description |
|---|---|
| [results/rounds.csv](results/rounds.csv) | 54,000 round-level records, including actions, old beliefs, rewards and jobs. |
| [results/seed_summary.csv](results/seed_summary.csv) | 540 policy/seed/phase summaries. |
| [results/summary.csv](results/summary.csv) | 18 policy/phase summaries with cross-seed means, sample SD and recovery metrics. |
| [results/paired_rush.csv](results/paired_rush.csv) | 30 matched Adaptive/Transfer rush comparisons. |
| [results/paired_summary.csv](results/paired_summary.csv) | Aggregated paired effect and positive/zero/negative counts. |

For metric definitions, analysis and limitations, see the [M5 experiment report](report/m5_experiments.md).

## Architecture

```mermaid
flowchart TD
    W[warehouse.py: model and payoff matrices]
    R[responses.py: dominance and expected payoff]
    E[equilibria.py: Nash and sequential game]
    A[agents.py: policies and belief updates]
    U[run.py: production simulation]
    M[metrics.py: seed and phase aggregation]
    D[dashboard.py: interactive views]
    N[warehouse_navigation.py: A-star and reservations]
    F[CSV results and figures]
    W --> U
    W --> A
    R --> A
    A --> U
    R --> E
    E -->|model validation| U
    U --> M
    U --> F
    M --> F
    U --> D
    M --> D
    W --> D
    R --> D
    E --> D
    D -->|selected actions| N
    N -->|grid routes| D
```

### Repository structure

```text
PickWise/
├── contracts.py              # Shared Python data structures
├── warehouse.py              # Game model and reward resolution (M1)
├── responses.py              # Strategic reduction and best responses (M2)
├── equilibria.py             # Pure/mixed and sequential equilibria (M3)
├── agents.py                 # Private decisions and belief updates (M4)
├── run.py                    # Full simulation and experiment runner (M5)
├── metrics.py                # Performance and paired analysis (M5)
├── pilot.py                  # Independent reduced reference
├── dashboard.py              # Interactive Streamlit application
├── dashboard_support.py      # Production-module adapters
├── dashboard_navigation.py   # Warehouse animation view
├── warehouse_navigation.py   # Discrete A* navigation and reservations
├── dashboard_smoke_test.py   # Streamlit UI interaction checks
├── requirements.txt          # Core dependency information
├── requirements-dashboard.txt
├── .streamlit/config.toml
├── docs/
├── fixtures/
├── tests/
├── results/
├── figures/
└── report/
```

## Optional 2D navigation model

The navigation extension consumes the production actions without changing the original game, payoffs, policies or experimental results. It depicts a 13 × 10 grid with shelf obstacles, two docks and two order-service cells.

R1 follows a shortest obstacle-free A* trip with a Manhattan heuristic. R2 uses space-time A* and R1's reservation table to avoid same-cell conflicts and opposite-direction edge swaps. Each travelling robot visits its assigned service cell, dwells for one tick, then returns to its dock. W remains parked.

For seed 0, round 101:

| Metric | Adaptive B/B | Transfer A/B |
|---|---:|---:|
| Game jobs | 1 | 2 |
| Game team points | 18 | 30 |
| Planned movement steps | 52 | 36 |
| Navigation trip ticks | 35 | 19 |
| Unsafe scheduled ticks | 0 | 0 |

The movement metrics are layout-specific illustrative results, **not** part of the 54,000-round game experiment. A duplicate claim is a strategic allocation conflict, not a robot collision. This is a discrete kinematic grid demonstration, not a physical dynamics simulator: ticks are not seconds, and the model does not simulate motor acceleration, friction, sensor readings, robot geometry or real-world safety.

## Testing and validation

Run all tests:

```bash
python -m unittest discover -s tests -v
```

**88 tests passed** in the integrated implementation, comprising the original 76 game and experiment tests, six dashboard adapter checks and six navigation checks.

The checks cover fixture payoff matrices, strategic reduction, equilibrium calculations, agent timing, repeatability, all 54,000 unique round keys, independent random draws, matched-seed differences, shortest-path validation against BFS, all nine action pairs, and collision-safe grid scheduling.

With dashboard dependencies installed, run the separate Streamlit interaction checks:

```bash
python dashboard_smoke_test.py
```

These tests exercise the four dashboard views, game-round and movement-tick controls, policy changes, batch settings and the payoff explorer.

## Team ownership

| Member | Original feature branch | Responsibility | Report |
|---|---|---|---|
| M1 | `feature/warehouse` | Warehouse model and payoff matrices | [Warehouse](report/m1_warehouse.md) |
| M2 | `feature/responses` | Dominance and best responses | [Responses](report/m2_responses.md) |
| M3 | `feature/equilibria` | Pure/mixed equilibria and game trees | [Equilibria](report/m3_equilibria.md) |
| M4 | `feature/agents` | Intelligent agent policies and belief updates | [Agents](report/m4_agents.md) |
| M5 | `feature/experiments` | Simulation, experiments, metrics and integration | [Experiments](report/m5_experiments.md) |

The dashboard and navigation extension were added separately on `feature/dashboard` without changing the original game modules or results.

## Documentation

- [Team execution handbook](docs/PickWise_Team_Execution_Handbook.pdf)
- [Shared API contracts](docs/contracts.md)
- [Dashboard demonstration guide](docs/Dashboard_Demo.md)
- [Payoff matrix fixtures](fixtures/payoff_matrices.json)
- [Experiment report](report/m5_experiments.md)

PickWise is an educational game theory project. Its synthetic rewards and controlled workload support reproducible comparisons, not claims about performance in an operating warehouse.
