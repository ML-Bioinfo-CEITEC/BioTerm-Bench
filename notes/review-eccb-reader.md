# Read-through as an ECCB attendee, target journal Frontiers in Bioinformatics

Persona: a working bioinformatician at ECCB who has heard of LLM agents, has
never run one on their own data, and is deciding whether this paper changes what
they do on Monday. Reviewed 2026-08-13 against the 16-page build.

## What lands

- **The opening question is the reader's own question.** "Can a language model do
  your routine command-line bioinformatics unaided?" is exactly what this person
  came to the session to find out, and the answer arrives in the next sentence
  instead of after four pages of framing.
- **Concrete verbs beat abstractions.** GTF to BED, coordinate-sorted BAM, allele
  frequencies, TPM. This reader recognises their own week and keeps reading.
- **Deterministic grading needs no defence to this audience.** They already
  distrust "an LLM judged it". Saying the file is either right or wrong is
  immediately credible.
- **The hardware ladder is the most actionable page in the paper.** It answers
  "can I do this at all", which for most labs precedes "which model is best".
- **The silent-failure result is the memorable one.** 44% of failures being
  well-formed files with wrong numbers is the sentence this reader repeats to
  their PI.

## What still blocks this reader

1. **They cannot yet run it.** The paper says the suite is released and
   containerised, but never shows the three commands. A Frontiers reader who is
   persuaded has nowhere to go except the repository root. **Fix: a short
   "Getting started" block with install, one-task smoke run, and full sweep.**
2. **"Agent" and "harness" are still assumed.** Terminus-2 and Harbor appear
   before either is explained in the reader's terms: that an agent is a loop
   which reads output, decides a next command, and repeats, and that the harness
   is what runs it in a container and grades the result. One sentence each.
3. **No sense of what a task looks like in the flow.** The worked example moved
   to an appendix during trimming. For this audience it is not an appendix item;
   it is the thing that makes the benchmark concrete. **Consider restoring a
   compressed version inline.**
4. **pass@1 / pass@4 / mean reward is three metrics for one idea.** The paper now
   leads with mean reward, but the reader still meets all three within a page.
   Consider stating once, early: "we report the fraction of single attempts that
   are correct; the appendix reports best-of-four for comparability."
5. **No guidance on what to delegate.** The per-task data exists but the reader
   is never told "formats and conversions are reliable, multi-stage variant logic
   is not". That sentence is the paper's most useful practical output and is
   currently left implicit.
6. **The federated/ELIXIR motivation is stated but not instantiated.** No worked
   picture of an agent running on an institutional node beside controlled-access
   data. One short paragraph would connect the motivation to the reader's
   infrastructure.

## Journal fit: Frontiers in Bioinformatics

- Length is not a problem. Frontiers Original Research permits far more than 16
  pages; the earlier 5--8 page target came from a preprint plan, not this
  journal. Stop trimming for length.
- Frontiers expects explicit **Data Availability** and **Author Contributions**
  sections, and a **Conflict of Interest** statement. None exist yet.
- Section structure is close to Frontiers' Introduction / Materials and Methods /
  Results / Discussion. Current headings are essayistic ("What hardware do you
  actually need?"). Keep them if submitting as a Methods or Perspective article;
  rename toward the standard set for Original Research.
- The benchmark-resource framing suggests **"Methods"** or **"Technology and
  Code"** article type, which fits a released suite better than Original
  Research.
- Figures are all vector PDF and colour-blind validated, which satisfies
  Frontiers' figure requirements.

## Priority order

1. Getting-started block (highest value per line).
2. One-sentence definitions of agent and harness.
3. The delegate/do-not-delegate sentence.
4. Data Availability, Author Contributions, Conflict of Interest.
5. Restore a compressed worked example inline.
