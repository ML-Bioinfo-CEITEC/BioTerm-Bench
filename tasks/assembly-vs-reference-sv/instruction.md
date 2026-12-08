`/app/data/reference.fasta` is the complete, circular chromosome of a bacterial
reference strain. `/app/data/assembly.fasta` is a draft assembly of a related
strain. Together its contigs cover the strain's whole chromosome; any contig may
be in either orientation.

Find every structural difference of at least 100 bp between the strain and the
reference. Each one is:

- `DEL`: reference sequence absent from the strain
- `INS`: strain sequence absent from the reference
- `INV`: a reference segment present in reverse-complement orientation
- `DUP`: a reference segment present twice, in tandem, in the strain

Ignore SNPs and indels shorter than 100 bp.

Write `/app/output/svs.tsv`, tab-separated, with the header
`type	ref_start	ref_end	length` and one row per event, sorted by
`ref_start`. Coordinates are 1-based and inclusive, on the reference. For
`DEL`, `INV` and `DUP`, `ref_start`..`ref_end` is the affected reference segment
and `length` its size. For `INS`, `ref_start` and `ref_end` are both the
reference base immediately before the insertion, and `length` is the inserted
length.

Write `/app/output/insertions.fasta` with one record per `INS`, named
`INS_<ref_start>`, holding the inserted sequence on the reference's forward
strand. Small breakpoint imprecision is tolerated.
