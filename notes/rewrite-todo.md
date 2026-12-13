# Preprint rewrite TODO

- Replace pending e-INFRA table cells after complete k=4 jobs.
- ~~Author affiliations~~ set 2026-08-13: Petr Simecek and Vojtech Bystry, CEITEC,
  Masaryk University, Czechia. Contribution statement and contact email still open.
- Add repository/archive URLs and versioned release identifier.
- Re-run related-work search immediately before public posting.
- Decide whether detailed task specifications belong in an appendix or data
  statement.
- Recheck every numerical claim against generated tables.
- Decide whether the frozen 8-task selection table stays in the main text or
  moves to an appendix if later result tables push the paper above 8 pages.
- Keep the main paper at 5–8 rendered pages; move operational detail to an
  appendix or repository documentation.

## Done 2026-08-12 (Claude session)

- Three-perspective review written to `notes/paper-review-perspectives.md`;
  edits 1--10 from its mapping table applied to `main.tex`.
- Added: worked task example, plain-language definitions, pass@4-needs-an-oracle
  paragraph, non-ranking caveat, threshold sensitivity, selection-circularity
  framing, measured failure taxonomy, tool-version pinning, scaffold limitation.
- Related work extended with BLADE, BioDSA-1K, and GeneBench-Pro; all three
  verified against the live listings before citing (GeneBench-Pro author list
  corrected to Li, Shringarpure, Wong, Ho).
- Corrected two claims that were wrong in draft: fixtures are *not* purely
  synthetic (most are deterministic reductions of reference data in the image),
  and images are published by *tag*, not digest.
- Main text is 8 pages; the bibliography spills ~700 chars onto page 9. Adding
  the e-INFRA tables will need a trim or an appendix move of Table 4.

## Page budget (2026-08-13 01:30 UTC)

Current build: 10 pages = ~9 main text + references + appendix. Target for the
main text is 5--8, so it is one page over *before* the e-INFRA hard-8 table and
its prose land (~0.75 page more).

Already done: selection receipt (was Table 4) moved to Appendix A; intro,
snapshot, and implications prose compressed.

Next trims, in the order they cost least:
1. Move the exclusions table (Table 2, 15 rows) to the appendix -- its point is
   already made in prose, and the raw rows are audit material.
2. Move the hardest-core-tasks table (Table 3) to the appendix; the six task
   names can stay inline as a sentence.
3. If still over, fold the worked example into a compact figure or trim its
   final two sentences.

Do not trim the failure-mode taxonomy, the pass@4-oracle paragraph, or the
hard-subset falsification result -- those are the paper's distinctive content.

## Metric policy (author decision, 2026-08-13)

Mean reward is the primary metric. Rationale from the authors: a
bioinformatician runs a task once, not four times keeping the best, so the
fraction of individual attempts that succeed is the operative number.

- Headline tables lead with mean reward; pass@1 second; pass@k last.
- pass@k is retained in exactly one role -- the contrast showing how much a
  best-of-n report overstates single-run capability. Do not delete it: the
  reliability-vs-solvability result *is* that contrast, and without pass@k
  there is no evidence for the paper's own argument against best-of-n.
