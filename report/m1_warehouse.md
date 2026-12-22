# M1 — Warehouse Environment and Normal-Form Payoff Model

## 1. Objective and assumptions

PickWise models decentralized order allocation in a warehouse. Two software
robots (R1 and R2) independently claim one of two available orders. Each round
starts with two fresh order opportunities. An unclaimed opportunity expires
at the end of the round. The agents do not observe each other's current
choice before committing their actions.

The environment maps the joint action to individual reward points, the number
of completed orders, and a duplicate-claim flag. Reward points are synthetic
utilities selected for the experiment. They are not monetary revenue, a
measured physical cost, or a real warehouse data set. The model abstracts
away travel times, robot motion, physical collisions, queue carryover and
battery usage.

## 2. Players, actions and phase schedule

The players are R1 and R2. Each player has the pure strategy set {A, B, W},
where A and B are claims on different orders and W means wait. The joint
action space has nine profiles. A always has value 8 points. B has a
phase-dependent value b.

| Rounds (inclusive) | Phase | A value | B value | Transfer k |
|---|---|---:|---:|---|
| 1–100 | Normal | 8 | 6 | 0 |
| 101–200 | Rush | 8 | 22 | 2 for the transfer policy; 0 otherwise |
| 201–300 | Recovery | 8 | 6 | 0 |

Each robot incurs a handling cost of 2 points when both claim the same
order. Exactly one copy of that order is completed. There is no handling
penalty for different orders or waiting.

## 3. Reward and completion rules

Let V(A) = 8, V(B) = b and V(W) = 0. For each joint action:

- W/W: both rewards are zero; zero completed orders.
- A/W, B/W or the reversed profile: the active claimant receives the full
  value; one order is completed.
- A/A or B/B: each robot receives half the claimed order value minus two
  points. Exactly one distinct order is completed and the duplicate flag is 1.
- A/B or B/A: both orders are completed. The A claimant receives 8 + k;
  the B claimant receives b − k. The duplicate flag is 0.

For a successful split, transfer k redistributes existing incentive points:

```text
(8 + k) + (b - k) = 8 + b
```

Thus the team total is independent of k for a fixed assignment. The transfer
can change aggregate performance indirectly by changing robot decisions.
For all joint actions, the total reward is the value of the distinct orders
claimed minus 4 points for a duplicate claim. A duplicated claim on a
sufficiently low-value order can yield a negative reward, representing a
penalty. The experimental values (6 and 22) remain positive.

## 4. Normal-form representation

The row is R1's action, the column is R2's action, and the ordered pair
is (R1 reward, R2 reward). The production matrix is generated from
`resolve()` for every profile; it is not hard-coded. All entries below
are reproduced by the implementation.

### Normal and recovery (b = 6, k = 0)

| R1 / R2 | A | B | W |
|---|---:|---:|---:|
| A | (2, 2) | (8, 6) | (8, 0) |
| B | (6, 8) | (1, 1) | (6, 0) |
| W | (0, 8) | (0, 6) | (0, 0) |

### Rush (b = 22, k = 0)

| R1 / R2 | A | B | W |
|---|---:|---:|---:|
| A | (2, 2) | (8, 22) | (8, 0) |
| B | (22, 8) | (9, 9) | (22, 0) |
| W | (0, 8) | (0, 22) | (0, 0) |

### Adjusted rush (b = 22, k = 2)

| R1 / R2 | A | B | W |
|---|---:|---:|---:|
| A | (2, 2) | (10, 20) | (8, 0) |
| B | (20, 10) | (9, 9) | (22, 0) |
| W | (0, 8) | (0, 22) | (0, 0) |

The rush matrix illustrates the conflict between individual reward and
warehouse throughput. Starting at B/B, a single robot that switches to A
would earn 8 rather than 9 points, even though the number of completed orders
would rise from one to two. With k = 2, its reward from switching becomes
10, while the robot remaining on B earns 20. The modified incentive therefore
makes that unilateral change attractive. This comparison motivates the
equilibrium and adaptation analyses in the other members' sections.
It does not imply guaranteed convergence of two independent learners.

## 5. Environment implementation and integration

![Warehouse dispatch flow](../figures/m1_dispatch_flow.png)

*Figure. One-round dispatch flow: both private actions are committed before
the environment resolves rewards and emits a joint outcome.*

`warehouse.py` exposes the agreed interfaces and uses only the Python
standard library and the shared types in `contracts.py`.

| Function | Input | Output |
|---|---|---|
| `phase_for(t, policy)` | One-based round and policy | (phase, b, k) |
| `resolve(x, y, b, k)` | Joint action and reward parameters | (r1, r2, jobs, duplicate) |
| `matrix(b, k)` | Reward parameters | Nine payoff pairs keyed by joint action |

The environment is deterministic and holds no mutable game state. The same
input always produces the same outcome. It rejects unknown actions and
policies, non-integer or out-of-range rounds, non-finite reward parameters,
negative order values and transfers outside [0, b]. The simulation
orchestrator owns the round counter, agents' private memories, random draws
and logs. M2 and M3 consume generated payoff matrices. M4 uses the current
phase's parameters for its decision rule, and M5 passes both committed
actions to the resolver and records the returned outcome.

Example of the handoff for a successful adjusted-rush split:

```python
from warehouse import phase_for, resolve
phase, b, k = phase_for(110, "transfer")
r1, r2, jobs, duplicate = resolve("A", "B", b, k)
# phase = "rush"; b = 22; k = 2
# r1 = 10; r2 = 20; jobs = 2; duplicate = 0
```

## 6. Verification

The automated M1 test suite checks:

- All 36 matrix cells across normal, rush, adjusted rush and the k = 1
  boundary against the agreed independent reference fixtures.
- Completion counts, duplicate flags, reward symmetry, deterministic behavior
  and conservation of team reward across every joint profile.
- Transfer sensitivity, including fractional transfer values and the upper
  bound k = b.
- All 1,800 valid round/policy combinations and invalid input handling.

Run from the repository root:

```sh
python -m unittest discover -s tests -p test_warehouse.py -v
python warehouse.py
```

Local verification on Python 3.12 passed all 12 M1 test methods. Including
the two original fixture tests, the complete starter suite reported 18 tests
with 14 passes and four deliberate skips for the pending M2–M5 features.
The analytical tables and CLI demonstration are available immediately.
The final integrated simulation and performance results remain the
responsibility of the complete team.

## 7. Source and limitations

The model implements the project brief's normal-form and environmental
interaction requirements and follows the team's proposed design in the
PickWise Team Execution Handbook (pages 10–15). The handling cost and order
values are modeling assumptions, rather than estimates from field data.
The matrix calculations support strategic analysis; they do not claim
validated real-world warehouse performance.
