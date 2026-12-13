Build a polygenic score end to end. Discovery: `/app/data/discovery.vcf.gz` and
`/app/data/discovery_pheno.tsv` (`IID`, `y`, `age`, `sex`). Target: `/app/data/target.vcf.gz`
and `/app/data/target_pheno.tsv` (same columns).

1. Discovery GWAS: for each variant OLS `y ~ 1 + dosage + age + sex` (dosage = ALT count; samples
   missing a genotype are left out for that variant); two-sided t-test p-value.
2. Select variants with p < 1e-5, then clump by distance: go through them from the smallest p
   upward and keep a variant unless it lies within 250,000 bp of an already kept variant.
3. Score target samples: sum of discovery beta x ALT dosage over kept variants; a missing
   genotype contributes beta x the mean ALT dosage of that variant in the target.
4. In the target, fit OLS `y ~ 1 + age + sex` (base) and the same plus the score (full).

Write `/app/output/clumped.tsv` (header `variant_id	beta	p`, the kept variants) and
`/app/output/r2.json` with keys `n_variants`, `r2_base`, `r2_full`, `delta_r2`.

Python 3 (numpy, scipy, pandas), R and bcftools are installed; there is no internet access and no PLINK.
