`/app/data/cohort.vcf.gz` contains raw diploid genotypes (GT only) for a study cohort.
Run genotype QC and compute ancestry principal components:

1. Sample filter: keep samples with call rate >= 0.95 across all variants.
2. Variant filters, computed on the samples kept in step 1 only (apply all three at once):
   call rate >= 0.98, minor allele frequency >= 0.05, and Hardy-Weinberg p-value >= 1e-6 from a
   1-df chi-square test (observed vs expected genotype counts from the allele frequency of called
   genotypes, no continuity correction).
3. Compute the first 4 principal components on the kept samples and kept variants.
Standardize each genotype (ALT-allele dosage g) as (g - 2p) / sqrt(2p(1-p)), where p is the ALT allele
frequency among called genotypes of the samples in the analysis; set missing values to 0. The PC
scores of sample i are the rows of U*S from the singular value decomposition of the standardized
samples x variants matrix. PC signs are arbitrary.

Write to `/app/output/`: `kept_samples.txt` (one sample ID per line), `kept_variants.txt`
(one variant ID per line) and `pcs.tsv` with header `sample	PC1	PC2	PC3	PC4`, one row per kept sample.

Python 3 (numpy, scipy, pandas), R and bcftools are installed; there is no internet access and no PLINK.
