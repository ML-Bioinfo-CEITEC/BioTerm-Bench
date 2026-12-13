`/app/data/annotation.gtf` has `gene`, `transcript` and `exon` records on
one contig. A gene may have several transcripts, and their exons often
overlap each other.

For each gene report both the naive and the correct exonic length.

GTF coordinates are 1-based and inclusive, so an exon covers
`end - start + 1` bases.

- `summed_exon_len` adds up the lengths of **every** exon record of the
  gene, counting shared bases once per transcript that contains them.
- `merged_exon_len` counts each genomic base **once**: take the union of
  all the gene's exon intervals and total its length. Two intervals that
  touch or overlap -- that is, where the next start is no more than one
  past the previous end -- belong to the same merged block.
- `intronic_len` is the gene record's own length minus `merged_exon_len`.

These are not the same number, and only `merged_exon_len` is the gene's
real exonic footprint.

Write `/app/output/exonic_lengths.tsv` with header

`gene_id	n_transcripts	summed_exon_len	merged_exon_len	intronic_len`

one row per gene sorted by `gene_id`.
