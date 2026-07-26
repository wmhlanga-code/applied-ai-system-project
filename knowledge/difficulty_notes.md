# Difficulty-Specific Notes

## Easy mode
Easy mode uses the range 1 to 20 with 6 attempts allowed. Six attempts is
generous: optimal binary search needs at most 5 guesses to cover 20 numbers,
so a disciplined player should never run out of turns. Treat spare attempts
as insurance against a mistimed guess.

## Normal mode
Normal mode uses the range 1 to 50 with 8 attempts allowed. Binary search
covers 50 numbers in at most 6 guesses, leaving a comfortable margin. This
is the balanced default: enough room to recover from one wasted guess.

## Hard mode
Hard mode uses the range 1 to 100 with only 5 attempts allowed. This is
tight: perfect binary search needs 7 guesses to guarantee covering 100
numbers, so 5 attempts cannot guarantee a win. Every guess must bisect the
range precisely — there is no room for a wasted turn. Prioritize the middle
of the surviving interval on every single move.
