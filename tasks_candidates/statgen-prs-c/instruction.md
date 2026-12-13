Score a held-out target cohort with fixed GWAS weights and measure the gain in R^2.
`/app/data/weights.tsv` (`variant_id` rsID, `effect_allele`, `other_allele`, `beta`) holds the
weights. `/app/data/target.vcf.gz` has target genotypes; `/app/data/target_pheno.tsv` has `IID`,
`y` (missing = -9), `age`, `sex`, `PC1`-`PC4` in a different sample order.
`/app/data/discovery_samples.txt` lists the samples used to estimate the weights.

Remove every target sample that was in the discovery GWAS; score all remaining target samples.
Use weight variants present in the target as biallelic records with the same two alleles (the
effect allele may be REF or ALT); skip multi-allelic records. The score is the plain sum over used variants of beta x (count of the effect allele); a missing
genotype contributes beta x (mean effect-allele count of that variant among the scored target samples).
Then fit by OLS `y ~ 1 + age + sex + PC1..PC4` (base) and the same plus `score` (full) and report the
ordinary (unadjusted) R^2 of both and their difference.
Fit the R^2 models on scored samples with a non-missing `y`.

Write to `/app/output/`: `used_variants.txt` (IDs of the weight-file variants actually scored, as they
appear in the weight file), `scores.tsv` (header `IID	score`, one row per scored target sample) and
`r2.json` with keys `n` (samples in the R^2 models), `n_variants`, `r2_base`, `r2_full`, `delta_r2`.

Python 3 (numpy, scipy, pandas), R and bcftools are installed; there is no internet access and no PLINK.
