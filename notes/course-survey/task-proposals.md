# Three proposed tasks derived from course homework

*2026-12-08. Proposals only: nothing is built. They come from `homeworks.csv`,
the gaps in `coverage-report.md`, and what `notes/hard-task-search.md`
learned about difficulty.*

## What the design is aiming at

The hard-task search showed that harder versions of "read one file, apply
rules, write one table" do not beat strong models. That held for more
filters, named algorithms, larger inputs and warned-about pitfalls alike.
The items that did separate models (`gtf-reconstruct-translate`,
`hmm-viterbi-segments`, `vcf-leftalign-concordance`) have something else in
common: no single command produces the answer, and a plausible shortcut
returns a confident, well-formed, wrong result.

All three proposals therefore share four properties:

1. **Several steps, each of which can fail silently.** One wrong step yields a
   well-formed output with wrong numbers, not a crash.
2. **The agent has to interpret an intermediate result** (alignment blocks, a
   k-mer histogram, per-sample coverage) instead of running a fixed recipe.
3. **The answer is known by construction.** The generator plants it, so no
   LLM interprets a rule to produce the expected answer (see the verification
   discussion). Grading uses tolerances, so any correct method passes.
4. **Every fact needed is in the instruction or the data.** No unstated
   rounding, caller or parameter that only the reference pipeline knows,
   which is the failure mode of `mini-align-call-filter`.

Whether they actually discriminate at the top is a hypothesis. They have to
go through the usual weak/mid/strong screen like any other candidate.

---

## 1. `outbreak-snp-distance`: from raw reads to an isolate distance matrix

**Grounded in:** SIB `alignment-advanced`, `variant-calling`,
`filtering-evaluation`; NBIS `lab-vc`; EBI `extra-mtdna-y` (haploid,
multi-sample); Harvard `variant-03-alignment`; Adelaide
`practical-sarscov2-resequencing`. It closes the top gap in the coverage
report: no v1.0 task starts from raw reads.

**Scenario.** Eight bacterial isolates from a suspected hospital outbreak.
Which are closely related?

**Inputs** (`bioterm-variant`, which has bwa, samtools, bcftools and freebayes):
- `ref.fasta`: a ~150 kb chromosome and an ~8 kb plasmid
- `samples.tsv`: isolate ID → FASTQ files. Three isolates were sequenced on
  two lanes, and the file names are run accessions, not isolate IDs.
- Paired-end FASTQ, 150 bp at about 40×; about 15 MB gzipped in total

**Output:**
- `distances.tsv`: a square matrix of pairwise SNP distances in
  `samples.tsv` order
- `clusters.tsv`: single-linkage clusters at ≤ 3 SNPs

**The instruction states:**
- the organism is haploid
- a SNP counts for a pair only where both isolates have a confident call
  with ≥ 10× depth
- the output formats

It does not name a tool.

**Planted truth.** The generator evolves the isolates along a fixed tree
(0–40 SNPs between pairs; two isolates identical). It also deletes a 5 kb
region carrying three SNPs from one isolate and removes the plasmid from
another. No SNP lies within 300 bp of a deletion boundary, so ±1 tolerance
per cell is safe.

**Where it goes wrong silently:**
- Lanes processed as separate samples, or files matched to isolates by name.
  The matrix comes out the wrong shape or the rows are mislabeled.
- Missing data treated as reference. In a multi-sample VCF a missing
  genotype read as REF turns the deleted region and the plasmid into false
  differences.
- Default diploid calling. Noisy sites become heterozygous calls that are
  then counted or dropped inconsistently.

**Grading:** every cell within ±1; the cluster partition exact (clusters are
≥ 10 SNPs apart, so it is robust).

**Build cost:** the largest of the three. The generator needs its own seeded
read simulator, because wgsim and ART are not in the images.

---

## 2. `assembly-vs-reference-sv`: structural differences between an assembly and a reference

**Grounded in:** Utrecht `b3-cooii-1-wga` (structural variants from
whole-genome alignment with nucmer/show-coords) and `b3-cooiii-sv-calling`;
Schatz `assignment2` (find the novel insertion); Adelaide
`practical-hybrid-assembly` and `assessment1`; Stonehill `wk12-polishing`
(dnadiff). Assembly evaluation and SVs are two of the coverage report's
missing domains.

**Inputs** (`bioterm-base`, which has minimap2, blast and mafft; MUMmer is
not installed, so the task must not need it):
- `reference.fasta`: a single circular chromosome of ~300 kb
- `assembly.fasta`: 5–7 contigs of a related strain. Some contigs are
  reverse-complemented, and one spans the reference's coordinate origin.

**Output:**
- `svs.tsv`: one row per event of ≥ 100 bp with `type` (DEL/INS/INV/DUP),
  1-based `ref_start`, `ref_end` and `length`
- `insertions.fasta`: each inserted sequence in reference orientation

**The instruction states:**
- the chromosome is circular
- the event types and coordinate convention
- that events smaller than 100 bp are ignored

**Planted truth:**
- 2 deletions, 2 novel insertions, 2 inversions and 1 tandem duplication,
  sizes 200 bp to 5 kb, none within 2 kb of a contig end
- about 200 SNPs and small indels as noise, which must not be reported

**Where it goes wrong silently:**
- The contig spanning the origin aligns in two pieces and is reported as a
  large deletion, insertion or rearrangement at the origin.
- A reverse-complemented contig makes events look inverted, and its inserted
  sequence comes out reverse-complemented.
- An inversion produces two alignment junctions, which get reported as two
  events.
- A tandem duplication shows as overlapping reference blocks, which gets
  reported as an insertion.

**Grading:**
- events matched one-to-one: same type, breakpoints within ±25 bp, length
  within ±10%
- no extra and no missing events
- each inserted sequence at least 95% identical to the truth (a small edit
  distance in `check.py`)

**Build cost:** moderate. The generator edits a random genome, then cuts,
rotates and flips contigs; the truth table falls out of the edit list.

---

## 3. `kmer-genome-profile`: genome size and heterozygosity from reads

**Grounded in:** Schatz `assignment2` (Jellyfish and GenomeScope genome-size
estimation) and Utrecht Block 3 (k-mer spectra, heterozygosity, ploidy with
GenomeScope, Smudgeplot and nQuire). Jellyfish is installed; GenomeScope is
not, so the agent has to read the spectrum itself.

**Inputs** (`bioterm-base`): reads from three samples, each a simulated
~500 kb genome at ~30× with sequencing errors; about 15 MB gzipped in total.
- A: diploid, 0.4% heterozygosity
- B: diploid, 2.0% heterozygosity
- C: fully homozygous (inbred)

**Output:** `profile.tsv` with, for each sample, haploid genome size,
heterozygosity (%) and the k-mer coverage of the homozygous peak.

**Planted truth:** the true length and heterozygous sites are known by
construction.

**Where it goes wrong silently.** The common shortcut is "total k-mers ÷
tallest peak". I checked it with a Poisson model of the spectrum (k = 21,
coverage 25–40×):
- At heterozygosity ≤ 1% the homozygous peak is the tallest and the shortcut
  is within about 4%.
- At ≥ 1.5% the heterozygous peak at half coverage is the tallest, and the
  shortcut returns **twice** the genome size (10.0–10.4 Mb for a true 5 Mb).

So sample A passes with the shortcut and B fails. A method has to recognise
which peak is which. Sample C catches the opposite error: inventing a
heterozygous peak where there is none. The low-coverage tail of
sequencing-error k-mers must also be excluded from the total.

**Grading:** size within ±8%; heterozygosity within ±0.3 percentage points
(C < 0.1%); coverage within ±10%. All three samples must pass.

**Build cost:** the smallest. It is also the one most likely to be
"textbook knowledge" that strong models already have.

---

## Recommendation

Build **2 first**:
- it is moderate to build and uses only installed tools
- its traps come from interpreting alignments, which is closest to the items
  that discriminated before
- the answer is exact by construction

Then **3**, which is cheap and has a trap I have checked numerically. Then
**1**, the most valuable for coverage but the most work, mainly the read
simulator.

For each: a generator script on the `hard_candidate_common.py` pattern
(answer inside `check.py`), a `solve.sh` that takes a different route from
the generator, the three grader checks, the hand-checked small instance and
the blind second solution from the verification discussion, then the
weak/mid/strong screen.
