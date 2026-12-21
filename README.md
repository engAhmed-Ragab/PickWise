# PickWise
Game Theory-Based Intelligent Warehouse Robot Cooperation System Using Python.

Two simulated robots select orders A, B or W (wait). A rush order creates a
strategic conflict. A payoff transfer on successful splits tests whether a
modified incentive improves decentralized cooperation.

## Get started (Python 3.12 recommended)
Run from the repository root:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe pilot.py
```

If Python 3.12 is unavailable, install it or use a compatible Python 3.10+
interpreter. No third-party dependencies are required for the starter.

**Starter status:** the five feature modules are interface skeletons.
Only the fixture checks and reference pilot run at this stage.
The five member acceptance examples are deliberately skipped pending implementation.
The pilot is a reduced A/B model for comparison; it is not the final project.

## Ownership
| Member | Branch | Python modules | Report |
|---|---|---|---|
| M1 | feature/warehouse | warehouse.py | report/m1_warehouse.md |
| M2 | feature/responses | responses.py | report/m2_responses.md |
| M3 | feature/equilibria | equilibria.py | report/m3_equilibria.md |
| M4 | feature/agents | agents.py | report/m4_agents.md |
| M5 | feature/experiments | run.py, metrics.py | report/m5_experiments.md |

Read `docs/PickWise_Team_Execution_Handbook.pdf` (your member's page 5-9,
model on pages 10-12, contracts on page 15). See `docs/contracts.md` for the
exact Python shapes and `fixtures/payoff_matrices.json` for independent inputs.
`fixtures/round_example.csv` illustrates one logging record.

After cloning the shared repository:

```powershell
git fetch origin
git switch feature/warehouse
```

Replace the branch with your assignment. Write implementation plus tests
and your report section. Remove your test skip after implementation.
Commit only your ownership files, and push your feature branch.
Open a pull request into main for review (M1→M2→M3→M4→M5→M1).
Keep the agreed interfaces unchanged unless consumers approve a change.
Merge producer PRs (warehouse and responses) early, then integrate the
remaining features. Update your branch with main before final testing.
