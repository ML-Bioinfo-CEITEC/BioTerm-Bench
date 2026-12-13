Score a held-out target cohort with fixed GWAS weights and measure the gain in R^2.
`/app/data/weights.tsv` (columns `variant_id` as CHROM:POS, `effect_allele`, `other_allele`,
`beta`) holds the weights; their alleles may be reported on either strand.
`/app/data/target.vcf.gz` (variant IDs are rsIDs) has target genotypes and
`/app/data/target_pheno.tsv` has `IID`, `y`, `age`, `sex`, `PC1`-`PC4`.

Harmonize each weight to the target by position: drop strand-ambiguous (palindromic A/T or C/G)
variants; otherwise accept a direct match, a REF/ALT swap, or either of those after
complementing both weight alleles; drop anything else. Score all target samples. The score is the plain sum over used variants of beta x (count of the effect allele); a missing
genotype contributes beta x (mean effect-allele count of that variant among the scored target samples).
Then fit by OLS `y ~ 1 + age + sex + PC1..PC4` (base) and the same plus `score` (full) and report the
ordinary (unadjusted) R^2 of both and their difference.

Write to `/app/output/`: `used_variants.txt` (IDs of the weight-file variants actually scored, as they
appear in the weight file), `scores.tsv` (header `IID	score`, one row per scored target sample) and
`r2.json` with keys `n` (samples in the R^2 models), `n_variants`, `r2_base`, `r2_full`, `delta_r2`.

Python 3 (numpy, scipy, pandas), R and bcftools are installed; there is no internet access and no PLINK.
