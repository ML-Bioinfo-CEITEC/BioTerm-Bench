Assign ancestry to a study cohort by projecting it onto a labelled reference panel.
`/app/data/reference.vcf.gz` (variant IDs are rsIDs) and `/app/data/reference_populations.tsv`
(sample, population) describe the reference; `/app/data/study.vcf.gz` has the study samples
(variant IDs are CHROM:POS, and the study's REF/ALT coding may differ from the reference's).

1. Use variants present in both files at the same position with the same two alleles. Where
   REF and ALT are swapped between the files, recode the study dosages to the reference's ALT.
2. Keep variants with reference minor allele frequency >= 0.05.
3. PCA on the reference only: standardize reference genotypes as (g - 2p)/sqrt(2p(1-p)) with p the
   reference ALT frequency among called genotypes, missing -> 0; take the first 2 right singular
   vectors V (variants x 2) of the standardized samples x variants matrix.
4. Project each study sample: standardize its dosages with the *reference* p (missing -> 0) and
   multiply by V. (Reference samples' own scores are U*S, i.e. on the same scale.)
5. Assign each study sample the population whose reference centroid in (PC1, PC2) is nearest
   (Euclidean). PC signs are arbitrary.

Write `/app/output/study_pcs.tsv` (header `sample	PC1	PC2`) and `/app/output/study_ancestry.tsv`
(header `sample	population`), one row per study sample.

Python 3 (numpy, scipy, pandas), R and bcftools are installed; there is no internet access and no PLINK.
