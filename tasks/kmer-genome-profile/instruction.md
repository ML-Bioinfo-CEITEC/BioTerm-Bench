`/app/data/` holds single-end Illumina reads from three individuals of
different, unsequenced species: `sample_A.fastq.gz`, `sample_B.fastq.gz` and
`sample_C.fastq.gz`. No reference genome is available.

For each sample, estimate from its k-mer spectrum (canonical k-mers, k = 21):

- `genome_size`: the haploid genome size in base pairs
- `heterozygosity_pct`: the percentage of haploid genome positions that are
  heterozygous
- `kmer_coverage`: the mean count of a k-mer that occurs once in the haploid
  genome and is identical on both haplotypes

You may assume that every individual is diploid, that heterozygosity is below
3%, that most of each genome is single-copy although some sequence is repeated,
and that the reads contain sequencing errors.

Write `/app/output/profile.tsv`, tab-separated, with the header
`sample	genome_size	heterozygosity_pct	kmer_coverage` and one row per sample,
using `A`, `B` and `C` as sample names. Estimates are graded with tolerances
suited to k-mer methods.
