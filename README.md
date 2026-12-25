# Set Cover Blitz — exact minimum set cover in least CPU

[![make.fun · u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499](https://make.fun/badge/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499.svg)](https://make.fun/bounty/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499)
[![rank](https://make.fun/badge/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499/KyoruuR/set-cover-blitz-1225/rank.svg)](https://make.fun/bounty/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499)
[![reward](https://make.fun/badge/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499/KyoruuR/set-cover-blitz-1225/reward.svg)](https://make.fun/bounty/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499)

![Python](https://img.shields.io/badge/python-3.13-blue)
![License](https://img.shields.io/badge/license-MIT-green)
![Exact](https://img.shields.io/badge/solver-exact-brightgreen)

Entry for the make.fun bounty "Set Cover Blitz: Minimum Subsets in Least
CPU". For each instance in a batch (universe up to 40 elements, up to 64
subsets) the program prints the size of a smallest cover, or -1 when the
universe cannot be covered. It reads the single `.in` file in
`MAKEFUN_INPUT_DIR` (default `/input`) and writes the matching `.out` file
in `MAKEFUN_OUTPUT_DIR` (default `/output`).

## Method

- Dedupe subsets and drop dominated ones (a subset of another subset can
  never help).
- Renumber elements so the hardest element — the one whose covering sets
  are smallest in total — has the highest bit index; the branching element
  of a residual is then its highest set bit.
- Upper bound from a greedy cover; lower bounds from the fewest largest
  subset sizes summing to the universe and from a maximal packing of
  elements no two of which share a subset.
- Decision search for k = lower bound, lower bound + 1, ... below the
  greedy bound, branching on the hardest uncovered element, pruning by
  residual size against the k largest subset sizes, by a packing bound
  near the root, and by memoizing residuals already shown uncoverable.
  The search is unrolled by depth into nested loops (a fixed template in
  `main.py`, compiled once per k) to remove per-node call overhead.

Verified locally: all 4 public examples pass (grade-local 100/100), and
4,000 random small instances match brute force.
