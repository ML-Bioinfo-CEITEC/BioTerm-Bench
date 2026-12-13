Three inputs in `/app/data`: `variants.vcf` (SNVs on an old assembly),
`blocks.tsv` (alignment blocks between the assemblies) and
`new_reference.fa` (the new assembly).

Lift every variant over and check it against the new reference.

Each block gives `old_chrom old_start old_end new_chrom new_start strand`,
all 1-based inclusive, and blocks do not overlap. For a variant at
`old_pos` inside a block, the new position is
`new_start + (old_pos - old_start)` on a `+` block and
`new_start + (old_end - old_pos)` on a `-` block. On a `-` block the
alleles are complemented (A<->T, C<->G).

`new_ref` is the base actually present at that new position in
`new_reference.fa`. A variant is `mapped` when `new_ref` equals the lifted
REF, and `ref_mismatch` when it does not. A variant inside no block is
`unmapped`.

Write `/app/output/remapped.tsv` with header

`old_chrom	old_pos	new_chrom	new_pos	new_ref	new_alt	status`

one row per input variant in input order, using `.` for all four new
columns of an `unmapped` variant.
