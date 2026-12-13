`/app/data/pairs.fasta` holds five sequence pairs, named `pair1_a` and
`pair1_b` through `pair5_a` and `pair5_b`.

Score the optimal **global** alignment of each pair under two gap models.
Report scores only, not alignments.

Both models score a match `+2` and a mismatch `-3`, and both penalise gaps
at the ends of the alignment exactly as gaps in the middle.

- `score_affine`: a gap of length `L` costs `10 + L`, so opening costs 10
  and every gap position costs a further 1.
- `score_linear`: a gap of length `L` costs `4 * L`.

A higher score is better and the penalties are subtracted. Report the score
of the best alignment, which for these sequences is not the same alignment
under the two models.

Write `/app/output/alignment_scores.tsv` with header

`pair_id	len_a	len_b	score_affine	score_linear`

one row per pair in `pair1`..`pair5` order, where `len_a` and `len_b` are
the input sequence lengths and both scores are integers.
