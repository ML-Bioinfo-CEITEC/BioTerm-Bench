# Design specification: 100-task IRT candidate bank

Status: **design only for families 14--25**. No fixtures, graders, oracle runs,
or model screens are implied by this document.

The bank contains 25 capability families with four variants each. Variants
`a`--`d` form a deliberate difficulty ladder within a family, but are locally
dependent items. Screening and final IRT selection should normally retain at
most one variant per family.

## Difficulty ladder used within every family

| variant | role | design target |
| --- | --- | --- |
| `a` | entry | smallest fair instance; exposes whether the capability exists |
| `b` | intermediate | more records plus one biologically realistic edge case |
| `c` | hard | interacting edge cases and stricter filtering or convergence |
| `d` | stress | largest laptop-safe instance; dense decoys and plausible shortcuts |

Difficulty must not come from an unstated convention. Every positional field,
coordinate system, tie break, rounding rule, convergence rule, and output
encoding belongs in the task contract.

## Families 1--13: already materialized candidates

| # | family (`-{a..d}`) | category | capability isolated | primary shortcut trap |
| --- | --- | --- | --- | --- |
| 1 | `gc-window-skew` | qc | sliding-window GC and GC skew | wrong coordinates or partial windows |
| 2 | `canonical-kmer-counts` | search | reverse-complement canonical k-mers | counting orientations separately |
| 3 | `pwm-bidirectional-scan` | search | two-strand PWM log-odds scan | reverse-coordinate conversion |
| 4 | `grouped-interval-union` | metadata | grouped half-open interval union | summing instead of merging |
| 5 | `reciprocal-interval-overlap` | metadata | two-sided overlap fractions | checking only one interval |
| 6 | `cigar-consumption-ledger` | alignment | SAM CIGAR consumption semantics | hard clips consuming query bases |
| 7 | `pileup-threshold-consensus` | alignment | depth/fraction consensus | applying only one threshold |
| 8 | `genotype-sample-qc` | variant | missingness, heterozygosity, dosage | wrong denominator for called sites |
| 9 | `pairwise-ld-r2` | variant | pairwise-complete dosage LD | global instead of pairwise missingness |
| 10 | `hwe-exact-test` | variant | conditional exact HWE test | chi-squared approximation |
| 11 | `deseq-median-ratio` | rnaseq | DESeq size factors | retaining zero-containing genes |
| 12 | `taxonomy-score-lca` | search | score-filtered taxonomic LCA | returning the best hit |
| 13 | `umi-directed-adjacency` | qc | abundance-directed UMI collapse | undirected connected components |

## Families 14--25: newly designed candidates

### 14. `iupac-translation-envelope-{a..d}` — metadata

Translate CDS records containing IUPAC ambiguity and report the deterministic
amino acid when all codon resolutions agree, otherwise the sorted set of
possible amino acids. Include phase, reverse-strand reconstruction, alternative
start handling, internal stops, and terminal partial codons.

- `a`: single-exon forward CDS, ambiguity confined to synonymous codons.
- `b`: multi-exon CDS with phase and resolvable/non-resolvable ambiguity.
- `c`: mixed strands, alternative starts, internal and terminal stops.
- `d`: overlapping transcripts with dense ambiguity and partial terminal codons.
- Trap: translating the literal ambiguity symbol or choosing one arbitrary base.

### 15. `minimizer-winnowing-{a..d}` — search

Generate a canonical k-mer minimizer sketch using a specified stable integer
hash. Select the rightmost minimum in each window and suppress consecutive
duplicate minimizer occurrences.

- `a`: unique minima and no ambiguous bases.
- `b`: reverse complements and tied minima.
- `c`: ambiguous-base breaks and overlapping duplicate windows.
- `d`: long sequences with dense ties, palindromes, and multiple contigs.
- Trap: Python's randomized `hash()`, leftmost ties, or global deduplication.

### 16. `degenerate-primer-amplicons-{a..d}` — search

Find paired amplicons from IUPAC-degenerate primers. Match the forward primer
and reverse complement of the reverse primer, enforce inward orientation,
per-primer mismatch budgets, 3-prime mismatch rules, and amplicon-length bounds.

- `a`: exact unique pairs.
- `b`: degeneracy with a uniform mismatch allowance.
- `c`: special 3-prime restrictions and overlapping candidate pairs.
- `d`: multiple contigs, decoy orientations, ties, and nested amplicons.
- Trap: searching the reverse primer without reverse-complementing it.

### 17. `splice-chain-equivalence-{a..d}` — metadata

Compare query transcript exon chains with an annotation and classify each as
exact, junction-equivalent within tolerance, contained, containing, or novel.
Use strand-aware introns and a deterministic precedence rule.

- `a`: exact versus novel chains.
- `b`: endpoint differences with identical introns.
- `c`: tolerance, retained introns, containment, and competing annotations.
- `d`: dense loci with ties, single-exon exceptions, and both strands.
- Trap: comparing transcript spans rather than ordered splice junctions.

### 18. `nearest-feature-signed-distance-{a..d}` — metadata

Assign each query interval to its nearest feature using zero-based half-open
geometry. Report overlap as distance zero and otherwise a signed distance to
the feature's transcription start site, oriented by feature strand, retaining
all exact ties.

- `a`: non-overlapping forward-strand features.
- `b`: overlaps and equidistant ties.
- `c`: mixed strands and queries spanning feature boundaries.
- `d`: multiple contigs, nested features, dense ties, and zero-length anchors.
- Trap: unsigned genomic distance or off-by-one distance at touching boundaries.

### 19. `trio-mendelian-state-{a..d}` — variant

Classify multiallelic trio genotypes as consistent, de novo candidate,
unresolved, or impossible. Treat allele indices explicitly, preserve phasing
when present, and apply depth/quality filters before inheritance logic.

- `a`: biallelic complete genotypes.
- `b`: missing alleles and filtered parents.
- `c`: multiallelic and mixed phased/unphased calls.
- `d`: sex-chromosome ploidy rules, compound records, and dense decoys.
- Trap: reducing every non-reference allele to a single Boolean ALT state.

### 20. `folded-sfs-projection-{a..d}` — variant

Build a folded site-frequency spectrum with variable missingness by projecting
called allele counts to a fixed chromosome count using the hypergeometric
distribution. Aggregate fractional contributions and report segregating-site
mass and singleton mass.

- `a`: complete diploid data without projection.
- `b`: one projection target and moderate missingness.
- `c`: multiallelic sites split into alternate alleles with projection.
- `d`: mixed ploidy, strict callable filters, and many near-boundary sites.
- Trap: dropping incomplete sites or scaling counts deterministically instead of projecting.

### 21. `tajima-d-windows-{a..d}` — variant

Compute windowed nucleotide diversity, Watterson's theta, and Tajima's D from
called genotypes. Specify callable chromosomes, segregating sites, window
boundaries, and the exact constants used for each sample size.

- `a`: fixed sample size and non-overlapping windows.
- `b`: missing calls with per-window fixed callable masks.
- `c`: variable callable chromosomes requiring site stratification.
- `d`: overlapping windows, multiallelic exclusion, and low-information windows.
- Trap: using the number of individuals where chromosome count is required.

### 22. `geneset-hypergeom-bh-{a..d}` — rnaseq

Test overlapping gene sets for enrichment using the inclusive upper-tail
hypergeometric probability, a declared universe, and Benjamini-Hochberg FDR
with reverse cumulative minima.

- `a`: disjoint sets and no p-value ties.
- `b`: overlapping sets and genes outside the universe.
- `c`: tied p-values, minimum-size filters, and empty intersections.
- `d`: hierarchical sets, many tests, dense ties, and deterministic ranking.
- Trap: `P(X=k)` instead of `P(X>=k)`, or uncorrected `p*m/rank` values.

### 23. `transcript-effective-tpm-{a..d}` — rnaseq

Compute sample-specific transcript effective lengths and TPM after allocating
ambiguous equivalence-class fragments by an explicitly specified iterative
abundance update. Report convergence iterations and gene-level aggregation.

- `a`: uniquely assigned fragments and fixed effective lengths.
- `b`: ambiguous pairs requiring one allocation update.
- `c`: iterative allocation, zero-abundance transcripts, and convergence tolerance.
- `d`: connected ambiguity components, length correction, and maximum-iteration fallback.
- Trap: equal splitting of every ambiguous class or normalizing before length correction.

### 24. `newick-patristic-distance-{a..d}` — search

Parse a Newick tree and compute selected leaf-to-leaf patristic distances,
lowest common ancestors, and clade membership. Branch lengths may use
scientific notation; internal labels are not leaf names.

- `a`: binary tree with positive decimal lengths.
- `b`: multifurcations and internal labels.
- `c`: quoted names, scientific notation, and zero-length branches.
- `d`: deep unbalanced tree, repeated internal support values, and rerooted-equivalent queries.
- Trap: counting edges or using topology-only distance.

### 25. `metagenome-equivalence-em-{a..d}` — search

Estimate taxon abundance from read equivalence classes with an EM algorithm,
effective-length correction, declared initialization, convergence criterion,
and deterministic maximum-iteration behavior.

- `a`: mostly unique reads with two taxa.
- `b`: several ambiguous classes and unequal effective lengths.
- `c`: disconnected ambiguity components and near-zero taxa.
- `d`: highly ambiguous connected graph, slow convergence, and decoy taxa.
- Trap: fractional equal splitting rather than abundance-weighted reassignment.

## Planned category balance

| category | families | candidate tasks |
| --- | ---: | ---: |
| alignment | 2 | 8 |
| metadata | 5 | 20 |
| qc | 3 | 12 |
| rnaseq | 3 | 12 |
| search | 7 | 28 |
| variant / population genetics | 5 | 20 |
| **total** | **25** | **100** |

## Selection constraints

1. Do not screen all four variants at k=4. Start k=1 and promote only families
   showing ability spread or informative failures.
2. Inspect every zero for specification ambiguity before calling an item hard.
3. Freeze fixtures before confirmatory runs.
4. Use a weak, middle, and strong development panel; a one-sided panel cuts
   either the floor or ceiling.
5. In the final IRT pool, retain at most one variant per family unless residual
   dependence is explicitly modeled and shown to be negligible.
