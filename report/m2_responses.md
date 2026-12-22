# M2: Dominance and Best Responses

## Purpose
This section finds which actions a rational robot would never choose, and what
each robot should do given its belief about the other. The actions are A, B and
W (wait). Order A is worth 8, order B is worth b, and k is the number of points
transferred from the B robot to the A robot when they split the orders.

## 1. Iterated elimination of strictly dominated strategies
An action is strictly dominated if another action pays strictly more against
every remaining action of the opponent. Such actions are removed one at a time
until none are left.

| Setting | Removed | Remaining actions per robot |
|---|---|---|
| Normal (b=6, k=0) | W (dominated by A) | A, B |
| Rush (b=22, k=0) | W (dominated by A), then A (dominated by B) | B |
| Adjusted rush (b=22, k=2) | W (dominated by A) | A, B |

In the rush, B pays more than A whether the opponent chooses A (22 > 2) or
B (9 > 8). Both robots therefore choose B, and order A is left unserved.
Each earns 9, for a team total of 18, although a split would earn 30.

## 2. Beliefs and best responses
Let q be a robot's belief that the other robot chooses A. After removing W,
the expected payoffs are:

- U(A) = 2q + (8 + k)(1 - q)
- U(B) = (b - k)q + (b/2 - 2)(1 - q)

| Setting | Choose A when | Choose B when | Indifferent when |
|---|---|---|---|
| Normal | q < 7/11 | q > 7/11 | q = 7/11 |
| Rush | never | always | never |
| Adjusted rush | q < 1/19 | q > 1/19 | q = 1/19 |

## 3. Effect of the transfer
With k = 2, moving from B to A against a B opponent raises the payoff from 9
to 10. B no longer dominates A, so splitting the orders can be stable. Because
the threshold q = 1/19 is low, a robot chooses A only when it strongly expects
the other to choose B.

## 4. Why strict dominance matters
With k = 1, A and B both pay 9 against B. A is then only weakly dominated and
must be kept, because removing it could discard a valid equilibrium.

## 5. Verification
The implementation in `responses.py` passes 5 unit tests using the team's
shared payoff matrices.