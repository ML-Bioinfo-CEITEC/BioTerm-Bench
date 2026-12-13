`/app/data/cohort.vcf.gz` contains raw diploid genotypes (GT only). Some participants are
duplicates or close relatives. Produce an unrelated, QC'd sample set and its ancestry PCs:

1. Sample filter: keep samples with call rate >= 0.95 across all variants.
2. Variant filters, computed on the samples kept in step 1 only (apply all three at once):
   call rate >= 0.98, minor allele frequency >= 0.05, and Hardy-Weinberg p-value >= 1e-6 from a
   1-df chi-square test (observed vs expected genotype counts from the allele frequency of called
   genotypes, no continuity correction).
3. Kinship on the kept samples and kept variants: phi_ij = (X^T X)_ij / (2M), where X is the
   standardized variants x samples matrix (defined below) and M the number of kept variants.
4. Pairs with phi > 0.177 are related. Process related pairs from the highest phi downwards; if
   neither sample of a pair was already removed, remove the one with the lower call rate (call
   rate over all variants in the input file; on a tie remove the sample whose ID sorts later).
5. First 4 PCs on the remaining samples and the kept variants.

Standardize each genotype (ALT-allele dosage g) as (g - 2p) / sqrt(2p(1-p)), where p is the ALT allele
frequency among called genotypes of the samples in the analysis; set missing values to 0. The PC
scores of sample i are the rows of U*S from the singular value decomposition of the standardized
samples x variants matrix. PC signs are arbitrary. The same standardization defines X in step 3.

Write to `/app/output/`: `removed_related.txt` (removed sample IDs), `kept_samples.txt` (final
samples), `kept_variants.txt`, and `pcs.tsv` (header `sample	PC1	PC2	PC3	PC4`).

Python 3 (numpy, scipy, pandas), R and bcftools are installed; there is no internet access and no PLINK.
