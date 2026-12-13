Run a covariate-adjusted GWAS of a skewed quantitative trait.

`/app/data/genotypes.vcf.gz` has QC'd genotypes. `/app/data/phenotype.tsv` (columns `FID`, `IID`, `trait`)
and `/app/data/covariates.csv` (columns `sample_id`, `age`, `sex` coded M/F, `batch` B1/B2/B3, `PC1`-`PC4`)
come from different systems: rows are in different orders, `sample_id` equals the VCF sample ID and
`IID`, missing traits are coded `-9` or `NA`, and some samples are absent from one of the files.

Analyse exactly the samples that are in the VCF and have a non-missing trait and complete covariates.
Covariates: age, sex (M = 1, F = 0), batch as indicator variables for B2 and B3 (B1 = reference),
and PC1-PC4. Genotype dosage = number of ALT alleles; samples with a missing genotype at a variant
are left out for that variant only.

Transform the trait of the analysed samples with a rank-based inverse normal transform:
Phi^-1((r - 3/8) / (n + 1/4)), r = rank (ties averaged), n = number of analysed samples.
For every variant fit `trait_INT ~ 1 + dosage + covariates` by OLS and report the two-sided
t-test p-value (df = n - 10). Report effects for the *minor* allele among the samples analysed at
that variant (if the ALT frequency is above 0.5, the effect allele is REF and the beta changes
sign). Add a column `eaf` (effect allele frequency) to `gwas.tsv` after `p`.

Write `/app/output/gwas.tsv` with header `variant_id	effect_allele	n	beta	se	p` (one row per variant;
`variant_id` = the VCF ID column as is; `n` = samples analysed for that variant) and `/app/output/lead.json` with keys `variant_id`,
`effect_allele`, `n`, `beta`, `se`, `p` for the variant with the smallest p-value.

Python 3 (numpy, scipy, pandas), R and bcftools are installed; there is no internet access and no PLINK.
