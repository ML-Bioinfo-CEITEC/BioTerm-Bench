# Literature review and positioning

Last searched: 2026-08-12. This is a working related-work receipt, not final
paper prose. Re-check publication status before submission.

## Bottom line

BioTerm-Bench is **not** the first benchmark of bioinformatics agents, terminal
tool use, scientific code generation, or privacy-motivated local models. The
closest new competitor is BioAgent Bench, which also runs agents through
multi-step command-line bioinformatics workflows and explicitly motivates
open-weight models for sensitive data.

The defensible niche is the intersection of:

- small, fixed, synthetic or carefully reduced fixtures that run on a laptop;
- real bioinformatics formats and ordinary command-line tools;
- narrowly specified artifact production with fully deterministic grading;
- both atomic format/tool tasks and an explicitly selected multi-stage hard
  subset;
- repeated attempts measuring reliability, not just best-case completion;
- broad evaluation of small/open models and institution-hosted models rather
  than only frontier proprietary agents;
- a reproducible evaluation kit an individual contributor can run inside a
  controlled local or university environment.

Use “designed as a compact, deterministic complement to...” rather than
“the first bioinformatics agent benchmark.” A stronger first-of-kind statement
would require a systematic review proving no prior benchmark combines all of
these properties.

## Closest benchmarks

| Work | Scope and scale | Execution/evaluation | Relationship to BioTerm-Bench |
|---|---|---|---|
| [BioAgent Bench](https://arxiv.org/abs/2601.21800) (2026) | 10 end-to-end bioinformatics tasks including RNA-seq, variant calling, and metagenomics; 10 models and multiple harnesses; controlled perturbations | Agents use specialist tools; outputs and pipeline progress are graded by an LLM judge against ground truth | Closest competitor. It is broader and more realistic end-to-end, and already makes the sensitive-data/open-weight argument. BioTerm-Bench differentiates through smaller fixtures, deterministic graders, atomic-to-multistage coverage, and k=4 reliability. Do not claim unique terminal bioinformatics workflows or unique privacy motivation. |
| [BixBench](https://arxiv.org/abs/2503.00096) (2025) | More than 50 real-world scenarios and almost 300 open-answer questions | Agents explore datasets using Python/R/Bash and interpret results; open-answer and multiple-choice accuracy | BixBench stresses open-ended scientific analysis and interpretation. BioTerm-Bench instead tests reproducible production of exact artifacts with deterministic oracles and commodity-sized data. |
| [GeneBench-Pro](https://doi.org/10.64898/2026.06.29.735386) (2026 preprint) | Hard, realistic multistage genomics, quantitative-biology, and translational-biomedicine analyses | Emphasizes ambiguity, statistical judgment, and consequential conclusions | Complementary opposite pole: judgment-heavy research analysis versus tightly specified terminal execution. Position BioTerm-Bench as testing execution reliability before consequential interpretation, not as more realistic science. |
| [BiomniBench-DA](https://www.biorxiv.org/content/10.64898/2026.05.12.724604v2) (2026 preprint) | 100 data-analysis tasks, 17 task types, multiple disease areas, based on high-impact papers and expert co-development | Process-level evaluation; reports that harness effects can exceed adjacent model-generation gaps | Motivates keeping the agent harness fixed and storing trajectories. BioTerm-Bench is smaller and more operational, with deterministic end artifacts rather than paper-grounded research replication. |
| [BioDSA-1K](https://arxiv.org/abs/2505.16100) (2025) | 1,029 hypotheses and 1,177 plans from 329 biomedical studies | Evaluates hypothesis decision, evidence alignment, reasoning, and code executability; uses schema captions so patient-level records are not sent to APIs | Much broader biomedical hypothesis validation. BioTerm-Bench focuses on concrete file/tool operations and can run wholly inside a controlled environment. |
| [Single-cell agent benchmark](https://pmc.ncbi.nlm.nih.gov/articles/PMC13064268/) (2026) | 50 public-data single-cell tasks with 18 metrics across synthesis, collaboration, knowledge, and completion | Multiple tools, languages, technologies, and agent frameworks | Deeper within one omics subfield; BioTerm-Bench spans formats/pipelines but does not assess nuanced single-cell interpretation. |
| [BioXArena](https://arxiv.org/abs/2605.15766) (2026) | Multimodal biomedical ML tasks across tables, images, text, sequences, omics, and structures | Executable ML development with released tasks, graders, runners, and trajectories | Tests biomedical ML construction, not routine Unix bioinformatics operations. |
| [ScienceAgentBench](https://proceedings.iclr.cc/paper_files/paper/2025/hash/f12b4df26344f3be803c06b555252efe-Abstract-Conference.html) (ICLR 2025) | 102 paper-derived tasks across four sciences | Output is a self-contained Python program; evaluates programs, results, and costs; three attempts; open and proprietary models/harnesses | Important precedent for task-level scientific-agent assessment and repeated attempts. BioTerm-Bench is bioinformatics-specific, shell/tool oriented, and uses concise deterministic artifact graders. |
| [BLADE](https://arxiv.org/abs/2408.09667) (2024) | 12 literature-derived open-ended research questions | Computational matching of multiple valid analyses against expert ground truth | BLADE embraces analytical multiplicity. BioTerm-Bench deliberately removes this ambiguity to isolate execution and reliability. |
| [BioCoder](https://academic.oup.com/bioinformatics/article/40/Supplement_1/i266/7700865) (Bioinformatics 2024) | 1,026 Python functions, 1,243 Java methods, and 253 Rosalind problems | Function-level code generation; static/manual/fuzz tests; pass@k | Strong deterministic bioinformatics coding precedent. BioTerm-Bench differs by giving an agent a terminal, files, installed tools, and responsibility for final artifacts rather than function completion alone. |
| [SciAgentGym](https://arxiv.org/abs/2602.12984) (2026) | Tiered multi-step scientific tool-use tasks and long-horizon workflows | Tool-action dependency graphs and tiered evaluation | General scientific tool orchestration rather than a compact real-format bioinformatics suite. |
| [RRBench / Agentic coding without the cloud](https://arxiv.org/abs/2607.21482) (2026) | 20 longitudinal cohort-data preparation tasks; 102 variables; consumer-grade open models | Automated evaluation of R code and produced data; local execution motivated by data governance | Very close on individual-contributor/local-model positioning but focuses longitudinal data cleaning, not bioinformatics file/tool pipelines. Cite it positively; it independently supports the need for locally deployable evaluation. |

## Candidate positioning paragraph

Recent benchmarks test complementary parts of computational life-science work:
BioCoder evaluates function-level bioinformatics code generation; BixBench and
GeneBench-Pro emphasize open-ended analysis and scientific judgment;
ScienceAgentBench evaluates paper-derived scientific programs; and BioAgent
Bench evaluates end-to-end bioinformatics pipelines and perturbation
robustness. BioTerm-Bench occupies a deliberately narrower systems layer. It
packages ordinary biological file formats and command-line tools into compact,
fully executable tasks with deterministic artifact-level graders, then repeats
each task to expose reliability. This design is meant for individual
contributors comparing locally deployable or institution-hosted models before
using an agent inside a controlled analysis environment. It complements rather
than replaces benchmarks of biological interpretation or autonomous discovery.

## Privacy and local deployment

The motivation is real but must be framed carefully:

- NIH [NOT-OD-25-081](https://www.grants.nih.gov/grants/guide/notice-files/NOT-OD-25-081.html)
  states that sharing controlled-access human genomic data with public
  generative-AI tools violates non-transferability provisions and warns that
  models trained on such data can themselves be data derivatives.
- The NIH [Genomic Data Sharing Policy overview](https://www.grants.nih.gov/policy-and-compliance/policy-topics/sharing-policies/gds/overview)
  requires responsible use of controlled-access genomic data.
- BioAgent Bench explicitly notes that sensitive patient data, proprietary
  references, and unpublished IP can make closed hosted models unsuitable and
  motivates open-weight alternatives.
- [RRBench](https://arxiv.org/abs/2607.21482) evaluates consumer-grade local
  open-weight agents because governance requirements can prohibit sending
  personal data to third-party services.

Safe claim: “A compact benchmark can help a laboratory or individual
contributor choose an agent/model combination that is deployable within its
approved data boundary.”

Unsafe claims to avoid:

- local execution automatically makes a system private, secure, HIPAA/GDPR
  compliant, or suitable for controlled-access NIH data;
- benchmark success establishes clinical validity or biological correctness on
  real patient data;
- university hosting is equivalent to on-device execution or satisfies every
  data-use agreement;
- synthetic fixtures measure re-identification, leakage, access control, or
  security.

## What the paper can claim as contributions

1. A compact, reproducible terminal benchmark spanning common biological
   formats and tools, with no large reference images or online data dependency.
2. Deterministic artifact-level graders and independently generated oracles for
   all tasks.
3. An explicit ceiling-detection and hard-task selection protocol, retaining
   tasks that distinguish development models while reporting selection bias.
4. Repeated-run reliability metrics (pass@1, pass@4, all-attempt reliability,
   scored failures versus operational errors) rather than a single best-case
   score.
5. Provider- and date-separated evaluation of small/open and university-hosted
   model cohorts, designed to be reproducible by an individual contributor.

## Literature gaps that remain useful

- Most realistic research benchmarks intentionally retain ambiguity and use
  expert or LLM judgment; fewer offer small CI-like bioinformatics regression
  tasks with exact artifacts.
- BioAgent Bench studies perturbation robustness, while BioTerm-Bench currently
  emphasizes repeated stochastic reliability. Adding controlled corruptions in
  a later version would strengthen the comparison.
- Several papers evaluate open-weight models, but few make model selection
  across laptop-to-university scales the central benchmark product.
- The current benchmark tests tool execution, not the human-in-the-loop review
  needed for consequential biomedical conclusions. Present that boundary as a
  feature of scope, not an omission to hide.

## Bibliographic metadata to transfer to `paper/references.bib`

- Chen, Z. et al. “ScienceAgentBench: Toward Rigorous Assessment of Language
  Agents for Data-Driven Scientific Discovery.” ICLR 2025. arXiv:2410.05080.
- Mitchener, L. et al. “BixBench: a Comprehensive Benchmark for LLM-based
  Agents in Computational Biology.” arXiv:2503.00096, 2025.
- Wang, Z., Danek, B., and Sun, J. “BioDSA-1K: Benchmarking Data Science Agents
  for Biomedical Research.” arXiv:2505.16100, 2025.
- Tang, X. et al. “BioCoder: a benchmark for bioinformatics code generation
  with large language models.” *Bioinformatics* 40(Suppl. 1):i266–i276, 2024.
  DOI: 10.1093/bioinformatics/btae230.
- Gu, K. et al. “BLADE: Benchmarking Language Model Agents for Data-Driven
  Science.” arXiv:2408.09667, 2024.
- Li, J. H. and Ho, A. J. “GeneBench-Pro: Evaluating Multistage Statistical
  Reasoning in Genomics, Quantitative Biology, and Translational Biomedicine.”
  bioRxiv 2026.06.29.735386. DOI: 10.64898/2026.06.29.735386.
- “BioAgent Bench: An AI Agent Evaluation Suite for Bioinformatics.”
  arXiv:2601.21800, 2026. Verify author list from the paper PDF before adding.
- Nixon, M. et al. “Agentic coding without the cloud: evaluating open-weight
  large language models on longitudinal data preparation tasks.”
  arXiv:2607.21482, 2026.
