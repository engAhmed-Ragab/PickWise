# PickWise M4: Robot policies and adaptation

M4 defines what each robot knows, how it chooses an order, and how it updates its belief about the other robot after both actions are revealed.

## State and learning rule

Each robot owns a separate `AgentState(robot_id, q, previous)`:

- `robot_id` is `1` or `2`; it is only consulted by the `split` policy (robot 1 takes A, robot 2 takes B).
- `q` is the robot’s belief that the other robot chooses A, starting at `0.5`. It is only consulted by `adaptive` and `transfer`.
- `previous` is the robot’s own last action, starting at `A`. It is only consulted by adaptive inertia.

After both choices are committed and revealed, `update(state, own, other)` returns a new state:

```
q_next = 0.8 * q + 0.2 * (1 if the other robot chose A else 0)
previous_next = own
```

Observing A raises `q` from `0.5` to `0.6`; observing B lowers it to `0.4`; two observed A actions give `0.5 → 0.6 → 0.68`. The state is carried across normal, rush and recovery rounds without a reset. `update` accepts every legal action, including W, because W is a legal action for a stored previous move.

## Policy table

`u`, `v` and `w` are the three supplied draws per robot per round. No policy ever emits W.

| Policy | Decision rule | Uses `q` | Uses `previous` | Draws used |
| --- | --- | --- | --- | --- |
| `greedy` | B when the posted B value exceeds A’s value (8), otherwise A; a tie goes to A | no | no | none |
| `uniform` | A if `u < 0.5`, otherwise B | no | no | `u` |
| `nash` | Rush (`b > 8`): B always. Normal/recovery: A if `u < 7/11`, otherwise B | no | no | `u` |
| `adaptive` | Score-based best response, then inertia, then exploration (below) | yes | yes | `u`, `v`, `w` |
| `transfer` | Same adaptive path; the reward change enters only through `k` supplied to `responses.scores` | yes | yes | `u`, `v`, `w` |
| `split` | Robot 1 → A, robot 2 → B | no | no | none |

## Decision order for the adaptive family

1. Compute expected scores with `responses.scores(q, b, k)` — the single score source.
2. Choose the higher score; an exact tie favours A.
3. **Inertia:** if `v < 0.35`, retain `previous` instead.
4. **Exploration:** independently, if `w < 0.04`, override the proposal with A if `u < 0.5`, otherwise B.
5. Only after both robots have committed is `update` called.

**Wait/inertia edge case.** Because `update` can store `W`, a state may carry `previous == "W"`. W is never selectable, so if inertia triggers while `previous == "W"`, the robot keeps the score-based best response instead. `explain` reports `inertia=False` and records the fallback in its reason string. A sweep test over all policies, beliefs, draws and `previous` values confirms W is never returned.

## Expected scores

`responses.scores(q, b, k)` returns:

```
E_A = 2·q + (8 + k)·(1 − q)
E_B = (b − k)·q + (b/2 − 2)·(1 − q)
```

| Setting | b | k | E_A | E_B | E_A(0.5) | E_B(0.5) | Best at q = 0.5 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Normal / recovery | 6 | 0 | 8 − 6q | 1 + 5q | 5.0 | 3.5 | A |
| Rush | 22 | 0 | 8 − 6q | 9 + 13q | 5.0 | 15.5 | B |
| Rush with transfer | 22 | 2 | 10 − 8q | 9 + 11q | 6.0 | 14.5 | B |

With `k = 2`, splitting still pays when the opponent takes B (A earns `8 + k = 10` against B’s duplicate 9), but against an A opponent B earns 20. At `q = 0.5` the best response in the rush therefore remains B; the transfer changes behaviour over time as repeated observations of B push `q` toward 0, below the indifference point `1/19`, where A becomes preferable. The `transfer` policy is not hardcoded to A.

## Validation

`choose` and `explain` raise `ValueError` for unknown policies, `robot_id` outside `{1, 2}`, `q` outside `[0, 1]`, invalid actions, malformed draws (not three finite numbers in `[0, 1)`), and reward parameters outside M1’s documented constraints (`b` and `k` finite real numbers, `b ≥ 0`, `0 ≤ k ≤ b`).

## Deterministic 15-round trace

`python agents.py` replays the schedule for policy `transfer`, seed `0`, logging robot 1 for rounds `95–109` (six normal rounds and nine rush rounds). It consumes three draws per robot per round in the reference order (robot 1 then robot 2, `u, v, w`), chooses both actions from the pre-round states, and logs `q` before `update`.

In this seed the robots settle into a stable role division: robot 1 chooses A every round while robot 2 chooses B (with a single exploration to A at round 109). Robot 1’s belief `q₁` therefore decays from `3.57 × 10⁻⁴` to `1.57 × 10⁻⁵`; robot 2’s belief rises to `0.997`. Four rounds use inertia; none use exploration for robot 1.

Full precision is in [`report/m4_agent_trace.csv`](m4_agent_trace.csv). Rounded rows:

| t | phase | q₁ | E_A | E_B | best | inertia | action |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 95 | normal | 3.57e-4 | 7.998 | 1.002 | A | 0 | A |
| 96 | normal | 2.85e-4 | 7.998 | 1.001 | A | 0 | A |
| 97 | normal | 2.28e-4 | 7.999 | 1.001 | A | 0 | A |
| 98 | normal | 1.83e-4 | 7.999 | 1.001 | A | 1 | A |
| 99 | normal | 1.46e-4 | 7.999 | 1.001 | A | 0 | A |
| 100 | normal | 1.17e-4 | 7.999 | 1.001 | A | 0 | A |
| 101 | rush | 9.35e-5 | 9.999 | 9.001 | A | 0 | A |
| 102 | rush | 7.48e-5 | 9.999 | 9.001 | A | 1 | A |
| 103 | rush | 5.98e-5 | 10.000 | 9.001 | A | 1 | A |
| 104 | rush | 4.79e-5 | 10.000 | 9.001 | A | 0 | A |
| 105 | rush | 3.83e-5 | 10.000 | 9.000 | A | 0 | A |
| 106 | rush | 3.06e-5 | 10.000 | 9.000 | A | 0 | A |
| 107 | rush | 2.45e-5 | 10.000 | 9.000 | A | 0 | A |
| 108 | rush | 1.96e-5 | 10.000 | 9.000 | A | 0 | A |
| 109 | rush | 1.57e-5 | 10.000 | 9.000 | A | 1 | A |

![M4 adaptation trace: belief q across rounds 95-109 with the rush interval marked](../figures/m4_adaptation.png)

*Figure: Robot 1’s belief `q` under the transfer policy (seed 0). The left panel shows the full 0–1 probability scale, where `q` appears on the baseline; the right panel zooms the y-axis to show the decay across the normal-to-rush boundary at round 101. The shaded region is the rush phase (`b = 22`, `k = 2`).*

## Sampling check

Across 10,000 independent `nash` draws in the normal setting (seed 2026), the observed A fraction was `0.6416` against the theoretical `7/11 = 0.6364`, a gap of `0.0052`, inside the handbook’s `0.03` investigation threshold.

## Test evidence

`python -m unittest discover -s tests -p "test_agents.py" -v` ran 35 M4 tests: all passed. They cover the belief update, all six policies, nash thresholds, inertia and exploration boundaries, the W/inertia fallback, input validation, purity, `transfer ≡ adaptive` before the rush, repeatability, the 10,000-draw sampling check, `explain`/`choose` agreement, and the 15-round trace replay.

The full suite (`python -m unittest discover -s tests`) ran 63 tests with 1 skip (M5’s starter `test_run`): all passed. All six policies also reproduced `pilot.py` exactly over 30 seeds × 300 rounds, including beliefs.

The trace and figure were regenerated with `python agents.py`. Plotting imports matplotlib lazily; matplotlib is an optional plotting dependency and is not required for the simulation or tests, and `requirements.txt` is unchanged.

## Limitation

The learning weights, inertia (0.35) and exploration (0.04) rates are proposed parameters, not tuned values. Independent inertia and exploration can break a coordination pattern but do not guarantee convergence to a split: on some seeds both robots can remain on the same order, which is why transfer performance is measured across matched seeds rather than claimed per run.
