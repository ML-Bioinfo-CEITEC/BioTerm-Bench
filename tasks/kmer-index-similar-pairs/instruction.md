`/app/data/sequences.fasta` holds 20000 sequences of 150 bases each.

Report every pair of sequences that shares at least **60 distinct 15-mers**.

A sequence's k-mer set is the set of distinct 15-base substrings at every
offset; count a k-mer once per sequence however often it occurs. The shared
count for a pair is the size of the intersection of their two sets. Use the
forward strand only.

Comparing all pairs directly means two hundred million comparisons and will
not finish in the time available. Build an index from each 15-mer to the
sequences containing it, then count shared k-mers only for pairs that
actually co-occur in some bucket. Almost every bucket holds one sequence,
so the work collapses.

Write `/app/output/similar_pairs.tsv` with header

`seq_a	seq_b	n_shared_kmers`

one row per qualifying pair, with `seq_a` the lexicographically smaller
name. Sort by descending `n_shared_kmers`, then by `seq_a`, then by
`seq_b`. If no pair qualifies, write the header alone.
