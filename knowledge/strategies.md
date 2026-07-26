# Guessing Strategy Playbook

## Opening move
On the very first guess with no feedback, aim for the middle of the range.
The midpoint guarantees the largest possible reduction of the search space
no matter whether the answer is higher or lower. Avoid guessing near the
edges (like 1 or the maximum) on the opening move — an edge guess can only
eliminate a small slice of the range.

## Binary search narrowing
After each hint, throw away the half of the range that cannot contain the
answer. If a guess was "Too High", the secret is strictly below it; if "Too
Low", it is strictly above. Always guess the middle of the range that
remains. This halves the candidates every turn and finds any number in a
range of N in about log2(N) guesses.

## Midgame discipline
Once the range is partly narrowed, resist the urge to jump to a hunch.
Keep bisecting the surviving interval. Jumping around wastes turns because
it does not cleanly cut the remaining possibilities in half.

## Endgame
When only two or three candidates remain, pick the middle one. If exactly
one candidate remains, guess it — it must be the answer. High confidence at
this stage is justified because the search space is tiny.

## Recovering from bad information
If the hints you received are contradictory (for example, a number was
reported both too low and too high), the feedback cannot be trusted. Reset
to the full range and start bisecting again from the middle rather than
following impossible constraints.
