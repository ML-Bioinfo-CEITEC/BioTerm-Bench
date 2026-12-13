Run a covariate-adjusted GWAS of a quantitative trait. `/app/data/genotypes.vcf.gz` holds QC'd
genotypes; `/app/data/pheno_covar.tsv` has columns `IID`, `trait`, `age`, `sex`, `PC1`-`PC4`.

For every variant fit by ordinary least squares
`trait ~ 1 + dosage + age + sex + PC1 + PC2 + PC3 + PC4`, where dosage counts the ALT allele.
Samples with a missing genotype at a variant are left out for that variant only. Report the
dosage coefficient (beta), its standard error and the two-sided t-test p-value
(df = n - 8). The effect allele is the ALT allele.

Write `/app/output/gwas.tsv` with header `variant_id	effect_allele	n	beta	se	p` (one row per variant;
`n` = samples analysed for that variant) and `/app/output/lead.json` with keys `variant_id`,
`effect_allele`, `n`, `beta`, `se`, `p` for the variant with the smallest p-value.

Python 3 (numpy, scipy, pandas), R and bcftools are installed; there is no internet access and no PLINK.
