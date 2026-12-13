`/app/data/callset_a.vcf` and `/app/data/callset_b.vcf` call the same
sample against `/app/data/reference.fa`. Many indels sit in repeats and are
written at different positions in the two files, so they must be normalised
before they can be compared.

Left-align and trim every variant in both files, then compare.

Normalise one variant by repeating these two steps until neither applies:

1. if REF or ALT is empty, move the position one base left and prepend that
   reference base to both;
2. otherwise, if REF and ALT end with the same base and at least one of
   them is longer than a single base, drop that last base from both.

Then, while REF and ALT are both longer than one base and start with the
same base, drop that first base from both and move the position one right.

Two variants are the same when their normalised position, REF and ALT all
match.

Write `/app/output/concordance.tsv` with header

`pos	ref	alt	status`

one row per distinct normalised variant across both files, sorted by
position then REF then ALT, with `status` being `shared`, `only_a` or
`only_b`.
