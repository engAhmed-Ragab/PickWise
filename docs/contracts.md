# Shared interface contract (v0.1)

See handbook pp. 10-15. Types and names below refine its proposed interfaces
to support independent work. Treat this version as the starting team contract.

## Model
A = normal order (8 points); B = 6 normal/recovery or 22 rush; W = wait.
Rounds 1-100 normal, 101-200 rush, 201-300 recovery. Each has two fresh jobs.
A/A earns 2 each; B/B earns b/2 - 2 each. A successful split earns (8+k,b-k)
for the A/B claimants respectively. A solo claimant opposite W receives the
full value; W/W earns zero. Count distinct claimed jobs, and set duplicate=1
only for A/A or B/B. k=2 applies only in the rush under the transfer policy.
For sensitivity experiments, k may vary. Use 0 <= k <= b.

## Common Python types
`contracts.py` defines Action, PayoffMatrix, Resolution, Reduction,
EquilibriumResult, AgentState, Draws, RoundRecord. These are plain standard-library types.

- M1: `resolve(x,y,b,k)` returns a tuple (r1,r2,jobs,duplicate).
  `matrix(b,k)` returns a dict mapping (row_action,column_action) to (r1,r2).
  `phase_for(t,policy)` returns (phase,b,k). Reject t outside 1..300.
- M2: `best_responses(matrix,player,opponent_action)` returns a tuple of
  the best actions in A,B,W order. Player is 1 or 2.
  `reduce_game(matrix)` returns Reduction with both survivors and a deletion
  log. Each log entry states player, removed action, dominating action.
  Strictly compare all currently surviving opponent actions.
  `scores(q,b,k)` returns (expected_A,expected_B).
- M3: `solve(matrix)` returns EquilibriumResult with pure joint actions
  and the pair of probabilities of A for R1 and R2 in an interior A/B equilibrium,
  or None if no unique interior solution. Document degenerate cases separately.
  `observed_normal(matrix)` returns leader action and contingent follower replies
  in a dictionary for the reduced A/B normal game.
- M4: `choose(state,policy,b,k,draws)` returns one action from the old state.
  AgentState has robot_id (1 or 2), q, previous. Draws = (u,v,w) three
  independent floats in [0,1). Use u for uniform/mixed/exploration action,
  v for inertia, w for exploration trigger. With q=0.5 the expected normal
  scores are (5,3.5); on observing A, q becomes 0.6.
  `update(state,own,other)` returns a new state.
- M5: `run(policy,seed)` returns 300 RoundRecord dicts; `metrics.summarize(rows)`
  returns per-policy/seed/phase metric dictionaries. Preserve the old beliefs
  on each logged row; never update one robot before both actions are chosen.

Policies: greedy, uniform, nash, adaptive, transfer, split.
Split is a coordinated reference: robot 1 chooses A, robot 2 B.
The reference pilot draws three numbers per robot per round in the same order,
for all policies. Use Random(seed) for reproduction.

## Fixtures and dependencies
Use `fixtures.load_matrix("normal")`, `load_matrix("rush")` or
`load_matrix("adjusted_rush")` to build and test while M1 implements.
Use boundary_k1 to check weak versus strict dominance. The sample row is
illustrative. These are reference inputs; the final simulation must call the
production resolver, solvers and policy modules.

Integration order: M1 and M2 publish stable outputs; M3 verifies equilibria;
M4 consumes scores/solutions; M5 integrates and runs all seeds.
