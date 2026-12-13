`/app/data/intervals.tsv` lists scored intervals on six chromosomes, in
shuffled order, with half-open coordinates: an interval covers `start` up
to but not including `end`.

For each chromosome, choose a set of intervals that do not overlap each
other and whose total score is as large as possible, and report that total.

Two intervals do not overlap when one's `end` is less than or equal to the
other's `start`, so intervals that merely touch may both be chosen. Every
chromosome is independent. Scores are positive, so the empty set is never
the best answer.

Five hundred intervals per chromosome is far too many to enumerate subsets
of; solve it exactly rather than greedily. Sorting by `end` and keeping,
for each interval, the best total achievable up to it gives the answer in
near-linear time. A greedy choice by score, or by earliest end, does not.

Write `/app/output/best_sets.tsv` with header

`chrom	n_intervals	max_score`

one row per chromosome sorted by name, where `n_intervals` is how many
intervals that chromosome has in the input and `max_score` is the best
total to two decimals.
