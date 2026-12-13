# Three-perspective review of `paper/main.tex`

Reviewed 2026-08-12 against the 7-page build. Each perspective lists strong
points, weak points, and challenges. The final section maps findings to edits.

---

## 1. AI / benchmark methodology expert

**Strong**

- Deterministic verifiers with a fixed agent (Terminus-2) and a fixed harness
  remove two large sources of variance that plague agent benchmarks.
- Repeated attempts (k=4) are reported as reliability, not just best-of-n.
- Operational errors are separated from scientific failures with a stated,
  reproducible rule, and exclusions are shown in their own table. Most
  benchmark papers silently absorb provider failures into the score.
- Clopper--Pearson intervals on explicit scored denominators, plus an
  item-discrimination statistic, are more statistical care than is typical.
- Hard-subset selection is frozen in a machine-readable receipt, and the paper
  volunteers its own selection bias.

**Weak**

- 25 tasks means every interval is wide, and the paper stops at saying so. It
  never states the operational consequence: with these denominators, adjacent
  models are statistically indistinguishable, so the tables must not be read
  as a fine-grained ranking.
- pass@1 is estimated from "the first scheduled attempt" only. That discards
  3/4 of the data and is noisier than the standard unbiased pass@k estimator
  over all n attempts. Worth stating as a deliberate, conservative choice.
- The hard-8 selection is circular by construction: tasks were kept because
  they discriminated three development models within a 10--80% pass band.
  Nothing yet shows they discriminate *other* models. The running 14-model
  panel is exactly the held-out test, and the paper should commit to reporting
  it as such — including the possibility that the selection fails to transfer.
- The 20% error-rate exclusion threshold is asserted, not justified. No
  sensitivity analysis at 10% or 30%.
- A majority of runs (15 of 23) are excluded. That is defensible but needs
  framing, or a reader concludes the benchmark mostly measures the provider.
- The fixtures are fixed-seed and synthetic, which is a genuine
  anti-contamination property — and the paper never claims it.
- Harness effects are known to rival model-generation gaps; holding the
  harness fixed controls this but also bounds external validity.

**Challenges**

- A saturation-driven benchmark needs a stated maintenance and versioning
  policy, or v3 becomes the same paper again.
- Cross-provider comparison is not identifiable: provider, quantization, and
  serving stack are confounded with the model.

---

## 2. Bioinformatician, not a benchmarks/AI specialist

**Strong**

- The task list is immediately recognizable: BAM/CIGAR, GTF, VCF trios,
  FASTQ QC, TPM. It reads like real weekly work, not toy puzzles.
- "Deterministic grading, no LLM judge" maps cleanly onto how a
  bioinformatician already thinks: the output file is either right or wrong.
- Laptop-runnable with compact fixtures lowers the barrier to trying it.

**Weak**

- The paper never shows a single task. There is no example of what the agent
  is told, what files it gets, or what the grader compares. For this reader
  that is the biggest omission in the manuscript — everything else is
  abstract until one concrete task is on the page.
- Unexplained vocabulary on first use: pass@1, pass@4, trial, reward, k=4,
  Terminus-2, Harbor, "protocol failure", "item discrimination".
- Tool provenance is invisible. Which samtools/bcftools versions? A
  bioinformatician knows results move between versions, and will want the
  image digests pinned.
- No statement of how the synthetic fixtures relate to real data scale and
  messiness, so "passes the benchmark" has unclear reach.

**Challenges**

- Persuading this reader that mini-fixtures predict competence on real,
  messy, large data — the honest answer is that they bound it from above.

---

## 3. Wet-lab researcher considering an agent instead of a bioinformatician

**Strong**

- Asks the reader's actual question: can a model do routine terminal
  bioinformatics unaided?
- The privacy framing matches a real constraint — consented human data that
  cannot be pasted into a public chatbot.

**Weak**

- **The single most dangerous misreading in the paper is unaddressed.**
  pass@4 counts a task as solved if *any* of four attempts passes, which
  presupposes an oracle that tells you which attempt was right. In real use
  there is no such oracle — that is the whole reason you wanted the
  bioinformatician. For an unsupervised user the relevant number is pass@1 or
  mean reward, and pass@4 is an upper bound on a supervised workflow.
- Nothing describes *how* failures fail. A crash is cheap; a plausible,
  well-formatted, silently wrong BED or VCF is expensive and may never be
  caught. Binary reward hides this distinction entirely.
- No practical guidance on which tasks are safe to delegate today and which
  are not, though the per-task table contains exactly that information.
- Cost and latency are mentioned as diagnostics but never translated into
  "what would this cost me per analysis".

**Challenges**

- Keeping the honest message — this measures execution on well-specified
  tasks, not judgment, study design, or whether the analysis was the right
  one — without making the benchmark sound useless.

---

## Mapped edits

| # | Finding | Perspective | Edit |
|---|---|---|---|
| 1 | pass@4 needs an oracle | wet-lab | New interpretation paragraph; explicit "without a verifier, read pass@1" |
| 2 | No concrete task shown | bioinformatician | Worked example of one task: prompt, fixture, grader |
| 3 | Silent-failure modes | wet-lab | Failure-character paragraph in limitations |
| 4 | Jargon undefined | bioinformatician | Plain-language gloss on first use of trial/reward/pass@k |
| 5 | Wide CIs preclude ranking | AI | Explicit non-ranking statement next to the headline table |
| 6 | Fixed-seed anti-contamination | AI | Claim it in the protocol section |
| 7 | Selection circularity | AI | Frame the running panel as the held-out test of selection transfer |
| 8 | 20% threshold unjustified | AI | State it as a preregistered convention + sensitivity note |
| 9 | Tool provenance | bioinformatician | Pin image digests in reproducibility |
| 10 | Delegation guidance | wet-lab | One sentence pointing at the per-task table as the practical artifact |
