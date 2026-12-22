# PickWise M3: Equilibrium analysis

M3 finds stable choices for the two robots and compares simultaneous play with a game where Robot 2 can see Robot 1’s move.

## Equilibrium results

| Scenario | Pure Nash equilibria | Mixed strategy for each robot (A, B) |
| --- | --- | --- |
| Normal shift | (A, B), (B, A) | (7/11, 4/11) |
| Rush without transfer | (B, B) | No interior mixture |
| Rush with a two-point transfer | (A, B), (B, A) | (1/19, 18/19) |

In the unadjusted rush, each robot earns 9 at (B, B) and would earn 8 by switching to A alone. The two-point transfer raises that switching payoff to 10, making both splits stable.

## Tree form (extensive form)

The diagram compares two versions of the normal-shift game:

- **Simultaneous choices.** A dashed line joins Robot 2’s decision nodes. Robot 2 chooses without seeing Robot 1’s move.
- **Observed first move.** Robot 2 can see Robot 1’s choice and replies B after A or A after B. Working backward from those replies, Robot 1 chooses A because it earns 8 instead of 6. The outcome is (A, B) with payoffs (8, 6).

The diagram is stored at `figures/m3_game_trees.png` and appears in the [M3 report](report/m3_equilibria.md).

All eight M3 tests passed.
