# Course homework vs. BioTerm-Bench: what the courses teach that the benchmark does not test

*2026-12-02. Compares `homeworks.csv` (224 items from the 21 courses whose
licence allows derivation) with the 66 task directories in `tasks/`, of which
50 are the frozen v1.0 set. The judgement is by topic and skill, made by
reading the item descriptions and the task instructions, not by any automatic
matching.*

## Where the two already agree

The benchmark is strongest on what one might call "file in, precise number or
table out" analytics, and that slice of the courses is well represented. The
shell text-processing exercises that open almost every course (grep, cut,
sort, uniq on GTF and FASTA files; counting features; awk filters on a
results table) correspond to `gtf-to-bed`, `fasta-rename-headers`,
`seqkit-fasta-stats` and the GTF/CDS/UTR tasks. The SAM/BAM inspection labs
(flagstat, stats, insert size, duplicates, flags, CIGAR) map onto the
alignment family (`flagstat-report`, `insert-size-stats`,
`bam-mark-duplicates`, `bam-pair-orientation-stats`,
`cigar-consumption-ledger-c`). The FastQC and Phred-score exercises map onto
the QC tasks. VCF querying and trio reasoning in Adelaide, Harvard and SIB
overlap with `vcf-to-tsv`, `vcf-trio-mendelian`, `vcf-denovo-strict` and
`vcf-trio-compound-het`. featureCounts and DESeq2 in NBIS, Aarhus and Harvard
overlap with `rnaseq-featurecounts-matrix` and `rnaseq-deseq2-contrast`, and
TPM with the three normalisation tasks. On the algorithmic side, k-mer
counting (MIT 6.096 PS1, HST.508), de Bruijn graphs (Schatz A3), Viterbi
decoding (6.047, 6.096, Langmead), six-frame translation and ORFs (HST.508),
Hardy-Weinberg (HST.508 PS3), LD r² (6.881 lab 1), bidirectional best hits
(Utrecht) and Fitch/NJ-style phylogenetics all have a counterpart.

So the overlap is real but concentrated: the benchmark covers the *analysis
of already-produced files* very well. What it mostly lacks is everything that
*produces* those files, and several whole domains.

## The biggest structural gap: nothing starts from raw reads

Almost every course's core is the path from FASTQ to a result: trim, map,
post-process, call. In the benchmark that path appears only in
`mini-align-call-filter`, which was left out of v1.0 because it was
under-specified. Every v1.0 alignment or variant task hands the agent a
finished BAM or VCF. Specifically missing:

- **Read mapping as a step.** bwa/bowtie2/HISAT2/STAR/minimap2 appear in a
  third of the course items; no v1.0 task requires running an aligner. bwa,
  bwa-mem2, minimap2 and STAR are already in the images.
- **Trimming as an output.** Courses trim with fastp, Trimmomatic, cutadapt,
  sickle; the benchmark measures adapters (`fastq-paired-adapter-qc`, not
  v1.0) but never asks for trimmed reads.
- **BAM post-processing chains.** Read groups, merging lanes, sort/markdup/
  index, BQSR (SIB, Harvard, EBI, NBIS). `bam-mark-duplicates` covers one
  step in isolation.
- **Variant calling and its evaluation.** HaplotypeCaller, GVCF joint
  genotyping, bcftools call, hard filtering, and (SIB) concordance against a
  truth set with precision/sensitivity. `grading-patterns.md` already
  describes hap.py grading (Pattern D), but no task uses it. freebayes and
  bcftools are in the images; GATK is not.

The hard-task notes explain why this is missing: end-to-end pipelines are
hard to specify tightly enough for exact grading. But truth-set grading with
thresholds (precision ≥ x, recall ≥ y) sidesteps the problem and is exactly
how SIB grades its own exercise. This is probably the single most valuable
gap to close, since it is what the courses consider the core skill.

## Domains the courses teach and the benchmark does not touch

**Genome assembly and assembly evaluation.** Assembly is one of the most
frequent topics (Schatz A2, Adelaide ×3, SGBC ×4, Stonehill, Utrecht, EBI
Trinity, Langmead's overlap-graph project). The benchmark has one toy de
Bruijn unitig task. Missing: running a real assembler, assembly statistics
(N50, contig counts; deterministic and easy to grade), assembly vs. reference
with MUMmer (nucmer/dnadiff/show-coords), and locating an inserted sequence
(Schatz A2's "secret message" is a ready-made exact-answer design). Also
k-mer spectrum analysis for genome size, heterozygosity and ploidy (Schatz A2,
Utrecht B3 with Jellyfish/GenomeScope/Smudgeplot/nQuire); Jellyfish is
already installed.

**Long reads.** ONT/PacBio QC and filtering, minimap2 long-read mapping,
long-read assembly and polishing (Racon/Pilon), long-read RNA-seq (EBI). The
benchmark has no long-read input at all.

**Structural variants and copy number.** DELLY/Sniffles/GRIDSS calling,
SV detection from whole-genome alignment (Utrecht B3), allele-specific copy
number with ASCAT (EBI). `bam-softclip-breakpoints` is the only adjacent task.
Parsing and comparing SV VCFs (breakend notation, reciprocal overlap of
deletions) would be deterministic.

**ChIP-seq and epigenomics.** Harvard's whole ChIP workshop: bowtie2, MACS2
peak calling, narrowPeak format, blacklist filtering and replicate overlap
with bedtools, deepTools signal profiles; Adelaide's Hi-C practical. The
benchmark's interval tasks (`grouped-interval-union-c`,
`reciprocal-interval-overlap-d`) are generic; nothing uses peak files,
blacklists, or fragment-pileup signal. bedtools is installed; MACS2 is not.

**Variant annotation and prioritisation.** SnpEff/VEP annotation, parsing
the ANN/CSQ fields, impact-based filtering with SnpSift, adding dbSNP IDs,
CADD scores, inheritance-model queries (GEMINI). This is a large part of
Harvard, Adelaide and SIB. The benchmark reasons about genotypes but never
about consequences. A pre-annotated VCF with an ANN field makes this fully
offline and deterministic, and snpEff and VEP are in `bioterm-variant`.
Somatic tumour-normal calling (Mutect2, Harvard) is a further, harder step.

**Population genetics beyond single statistics.** The benchmark has HWE, LD
r², genotype QC and haplotype EM. Courses add PCA on genotypes and LD pruning
(PLINK, smartpca), case-control association tests and GWAS power (6.881 lab
2, 7.91J PS5), F3/D statistics (Adelaide), IBS similarity between
populations (6.881 lab 9), and eQTL mapping by regression (6.047 PS4, whose
eQTLs are planted, so the answers are known; 6.881 lab 7). Association tests
and eQTL regression are deterministic and fit Pattern C well. PLINK is not
in the images.

**Transcript-level RNA-seq.** Salmon/kallisto quantification, tximport
tx2gene aggregation, transcript-level DE, isoforms, LRT and multi-factor or
interaction designs, LFC shrinkage (Harvard DGE, EBI, SGBC). The benchmark's
RNA-seq family is gene-level only. Salmon and tximport are installed.
Aggregating transcript estimates to genes is an easy deterministic task with
a classic trap (summing TPM vs. counts).

**Functional enrichment.** GO/pathway over-representation with a
hypergeometric test, background choice, multiple testing (HST.508 PS4, EBI
g:Profiler, SGBC gage/pathview). `counts-fisher-bh-fdr` tests per gene, never
per gene set. An offline gene-set file makes this deterministic, and the
background-choice decision is exactly the kind of silent trap the hard-task
search found discriminating.

**Genome annotation.** Gene prediction (Prokka, Prodigal, Augustus, MAKER),
BUSCO completeness, comparing an annotation to a reference (bedtools
jaccard, `gt eval`), functional naming with InterProScan. The benchmark
parses existing GTFs very thoroughly but never produces or compares
annotations; `fasta-longest-orf` is the nearest neighbour.

**Metagenomics and microbial ecology.** Binning and bin quality
(MetaBAT/CheckM), Kraken/Centrifuge classification and report parsing, host
read removal, 16S amplicon analysis (DADA2 ASVs, OTU clustering), and
alpha/beta diversity including UniFrac (IAB, Adelaide A5, SGBC). The
benchmark covers read-level abundance and LCA. Diversity indices (Shannon,
Simpson, Bray-Curtis, UniFrac on a given tree) are deterministic,
self-contained and a clear gap.

**Comparative genomics and phylogenetics beyond Fitch/NJ.** Profile-HMM
homology search and gene-family counting (Utrecht's hmmsearch p53 count and
jackhmmer, an exact-answer design), gene/species tree reconciliation and
duplication/loss counting (Utrecht, NOTUNG), Robinson-Foulds distance and
consensus trees (6.047 PS5), UPGMA and linkage clustering (6.096 PS3),
pan-genome core/accessory matrices (SGBC Roary), ML trees with IQ-TREE, MSA
trimming, and co-variation (mutual information) between MSA columns (7.91J
PS4). Of these, RF distance, UPGMA, reconciliation counts and pan-genome
presence/absence are deterministic and small. HMMER is not installed.

**Classic sequence algorithms.** Surprisingly, there is no pairwise alignment
DP task (Needleman-Wunsch/Smith-Waterman with affine gaps), though it is in
seven course items. Also missing: BWT construction/inversion and FM-index
backward search (7.91J PS2 ships an expected-output file; Schatz A4),
forward-backward posterior decoding (only Viterbi exists), HMM training from
labelled data (Langmead's Frankengenome), Nussinov RNA folding, minimizer and
MinHash sketching (Schatz A4), edit distance in linear space, primer
selection by local alignment (IAB). All are deterministic. The earlier
hard-task search found that "textbook algorithm implemented exactly" rarely
separates strong models, so these would mainly add coverage at the lower and
middle ability range rather than ceiling.

**Coordinate conversion.** liftOver between assemblies (Schatz A5). Small,
deterministic, notorious for off-by-one and strand traps; not in the
benchmark.

## Skills rather than domains

Three recurring course themes are not domains but shape real work:

- **Many samples at once.** Courses constantly loop over samples, build
  sample sheets and aggregate per-sample outputs (MultiQC, per-sample
  flagstat, joint genotyping). Most benchmark tasks have one input file.
  Multi-sample tasks test bookkeeping (sample naming, pairing R1/R2, missing
  samples), which is where agents tend to fail clerically.
- **Workflow tooling.** Nextflow, Snakemake, WDL, Slurm, GNU parallel, git.
  Harbor's single container rules out Slurm, but "write a Snakemake/Nextflow
  workflow that produces these outputs" is gradable from the outputs.
- **Public-data retrieval.** SRA/ENA/GEO accessions and metadata (EBI,
  UMCU). The repo already has `docs/live-network-pattern.md` and mentions DB
  tasks, but no such task exists in `tasks/` today.

## Gaps that probably should stay gaps

Some course content does not fit BioTerm-Bench's commitments: GUI and web
tools (IGV, SeqMonk, WebApollo, g:Profiler web, Swiss-PdbViewer), stochastic
methods without a fixed answer (Gibbs motif sampling, k-means, UMAP/Leiden
clustering in single-cell), large references (human WGS, 64 GB scRNA
notebooks), cluster administration (Slurm, modules, ssh), and essay or
ethics items. Single-cell RNA-seq could still contribute its deterministic
part: per-cell QC metrics and filtering from a small count matrix. Protein
structure (RMSD between PDB models, contact counts) is deterministic but a
domain the benchmark has so far not claimed.

## If we were to pick

Ranked by how often the courses teach it, how cleanly it grades, and whether
the images already have the tools:

1. Read mapping + variant calling graded against a truth set (precision/recall
   thresholds); tools present.
2. Variant annotation parsing and prioritisation from a pre-annotated VCF;
   snpEff/VEP present.
3. Assembly statistics and assembly-vs-reference comparison, including the
   "find the insertion" design; needs an assembler and MUMmer.
4. Transcript-to-gene aggregation and transcript-level quantification; Salmon
   and tximport present.
5. Gene-set enrichment with a background-choice trap; pure Python/R.
6. Diversity indices and UniFrac; pure Python.
7. ChIP peak handling (blacklist, replicate overlap, FRiP); bedtools present.
8. k-mer spectrum genome size/heterozygosity; Jellyfish present.
9. Pairwise alignment DP and BWT/FM-index; pure Python, low ceiling.
10. Long-read QC and mapping; minimap2 present, needs small ONT test data.

Courses whose public data makes a direct starting point possible: SIB (one
~90 MB tarball, truth set included), Schatz (data in repo, CC0), Aarhus
(Zenodo), MIT 6.096 PS1 and 6.047 PS4. Licences still need care: MIT and
NBIS are CC BY-NC-SA, which a derived task in an Apache-2.0 benchmark cannot
meet, so those are ideas only.
