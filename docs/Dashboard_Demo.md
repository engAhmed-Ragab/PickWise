# PickWise interactive dashboard (optional demo)

This is a presentation layer over the integrated PickWise simulator. The
original warehouse, responses, equilibria, agents, run, metrics, contracts,
pilot, reports and results files remain unchanged. The app computes results
using the production functions and never overwrites CSV files or plots.
The original order boards display task allocation. The optional Warehouse simulator adds a separate discrete navigation illustration.

## Run

From the repository root (tested with Python 3.12.2):

    python -m pip install -r requirements-dashboard.txt
    python -m streamlit run dashboard.py

Open the Local URL printed in the terminal (usually http://localhost:8501).
For a presentation, maximize the browser window and keep the terminal open.
Stop the server with Ctrl+C. No API key or external data is required.

The dashboard dependencies are separate from requirements.txt. The base
simulation can still run without any dashboard package:

    python run.py --seeds 30 --rounds 300 --no-figure

## A two-minute live demo

1. Open Live simulation. Default seed 0 and Adaptive vs Transfer.
2. Click End normal (100) to show both policies make the same A/B split.
3. Click Next (101). Adaptive produces B/B (one job, 18 team points);
   transfer produces A/B (two jobs, 30 team points; individual 10 and 20).
4. Inspect exact decision reasoning to reveal the agents' old beliefs,
   expected scores, random draws, reasons and resulting belief update.
   Autoplay or move the slider to replay other rounds; do not imply that
   the transfer improves every round (for seed 0, round 109 it does not).
5. Open Experiment results. The default executes 6 policies, 30 seeds,
   300 rounds: 54,000 validated records. Highlight throughput, duplicate
   rate, the matched-seed chart and the reward-gap limitation.
6. Open Game theory lab. Switch Normal / recovery to Rush — no transfer
   and Rush — transfer. Pure Nash equilibria are green; the production
   elimination log and expected-payoff explorer use M2/M3.

At 30 seeds expected rush throughput: adaptive 1.0690, transfer 1.8197,
fixed split 2.0000 jobs/round. Matched mean gain 0.7507 and 30/30 seeds
positive. Fixed split is a coordinated reference. Transfer increases
rush reward disparity compared with baseline; this is synthetic allocation,
not a physical warehouse deployment.

## Tests

    python -m unittest discover -s tests -v
    python dashboard_smoke_test.py

The first command adds six adapter checks and six navigation checks to the original
76 tests (88 total). The second uses Streamlit AppTest to exercise all four
dashboard views, round/tick navigation, policy selection and batch settings.

## Design / implementation

- dashboard.py: Streamlit interface, charts, interactive controls, and replay.
- dashboard_support.py: thin adapter calling run.run, run.run_batch,
  metrics.summarize/aggregate/paired_rush/paired_summary, warehouse.matrix,
  responses.reduce_game/scores, equilibria.solve and agents.explain/update.
- requirements-dashboard.txt: separate tested visualization dependencies.
- .streamlit/config.toml: presentation theme and disabled usage statistics.
- tests/test_dashboard_support.py and dashboard_smoke_test.py: checks.


## Optional Warehouse simulator (2D navigation)

Choose **Warehouse simulator** in the sidebar. Default: seed 0, game round
101, Adaptive vs Transfer. Toggle Play navigation animation or advance
Movement tick manually; adjust speed, reset to docks, or skip to Finish.
Use desktop browser width for side-by-side maps.

The 13 x 10 illustrative grid has six fixed shelf blocks, two docks and two
order-service cells. Each robot receives its order assignment directly from
the production RoundRecord (x, y). Grid motion is four-connected, unit-cost,
one cell per discrete tick or one wait. A* with a Manhattan heuristic computes
R1's outbound trip and return (one service dwell); R2 uses space-time A* with
R1's reservation table to avoid same-cell and opposite-direction edge
conflicts. The return trip and dwell are extra navigation assumptions;
W remains at dock. All nine A/B/W combinations are tested.

For the default demonstration Round 101, Adaptive B/B has game jobs 1/2,
18 game points, 52 planned movement steps and 35 navigation ticks. Transfer
A/B has game jobs 2/2, 30 game points, 36 planned steps and 19 navigation
ticks. Both planned schedules have zero unsafe ticks under the discrete
grid definition. These mobility numbers depend on the illustrative layout;
they are not results of the original 54,000-round performance analysis.
For an example of reservation scheduling, B/A independent shortest-path
round trips have two unsafe ticks; the scheduled grid paths have none.

The UI explicitly distinguishes strategic duplicate claims from physical
collisions. Both robots may visit the same service cell sequentially, but
the original game counts that order only once. This navigation is an optional
visual extension, not an accurate physical/dynamics simulator: no geometry
of robot bodies, acceleration, sensors, battery, real-time calibration or
real warehouse measurements. Ticks are not seconds; playback speed is only
a display setting. The coordinated navigation planner is separate from the
decentralized game decision mechanism.

Additional files:

- warehouse_navigation.py: A*, reservation scheduling, collision validation.
- dashboard_navigation.py: interactive plotted warehouse, playback and metrics.
- tests/test_warehouse_navigation.py: shortest path vs BFS, nine action pairs,
  vertex and swap checks, separation of game decisions from navigation.
