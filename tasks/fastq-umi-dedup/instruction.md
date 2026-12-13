`/app/data/reads.fastq` holds 50-base reads. Each read name ends with
`_UMI:` followed by a six-base UMI, as in `@read0001_UMI:ACGTAC`.

Collapse PCR duplicates and summarise per UMI.

Two reads are duplicates of the same molecule when they share **both** the
UMI and the **first 20 bases** of the sequence. From each such group keep
exactly one read: the one with the highest mean base quality (Phred, ASCII
minus 33, averaged over all 50 bases). If several tie, keep the one whose
read name sorts first lexicographically.

Write `/app/output/dedup.tsv` with header

`umi	n_reads	n_kept	kept_ids`

one row per UMI sorted lexicographically, where `n_reads` is how many reads
carry that UMI, `n_kept` is how many molecules survive, and `kept_ids` is
the comma-separated list of kept read names (without the `_UMI:` suffix)
sorted lexicographically, with no spaces.
