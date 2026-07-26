# Common Mistakes To Avoid

## Ignoring a hint
The most common mistake is guessing a number that a previous hint already
ruled out — for example guessing 30 again after being told 40 was too high
and 20 was too low, then guessing outside 21-39. Every new guess should fall
inside the range that survives all previous hints.

## Linear scanning
Guessing 1, then 2, then 3 wastes turns. Linear scanning finds the answer in
up to N guesses instead of log2(N). Always bisect instead of counting up.

## Panic guessing near the end
When attempts run low, players often abandon strategy and guess randomly.
The opposite is correct: with a narrow range, the middle guess is almost
certainly right or one away. Stay disciplined precisely when it is tightest.

## Off-by-one on bounds
"Too High" means the secret is strictly less than the guess, so the new
upper bound is guess minus one, not the guess itself. Forgetting the minus
one leaves a dead candidate in the range.
