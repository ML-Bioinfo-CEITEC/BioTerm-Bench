# Batch 8: 52 candidates for later IRT selection

Generated 2026-08-25 by `scripts/generate_irt_candidates_batch8.py`.

## Design

The bank contains 13 capability families with four fixed-seed variants each:
GC windows, canonical k-mers, bidirectional PWM scanning, interval union,
reciprocal overlap, CIGAR accounting, pileup consensus, genotype QC, LD,
exact HWE, DESeq size factors, taxonomy LCA, and UMI adjacency.

The variants intentionally vary fixture size and thresholds. They are useful
for screening but are **not automatically locally independent IRT items**.
Final selection should normally retain at most one item per family, inspect
residual correlations, and avoid choosing a variant merely because it happened
to land in a desired pass-rate band in the development panel.

## Verification gates

All 52 must pass:

1. `scripts/validate_task.py` (structure and syntax);
2. `scripts/check_oracle.sh` (accepts the reference answer);
3. `scripts/check_grader_rejects.sh` (rejects a corrupted answer);
4. `scripts/check_grader_tolerant.sh` (accepts negligible numeric reformatting).

The generated manifest is `configs/v10_irt_batch8_manifest.tsv`; the exact
task list is `configs/v10_irt_batch8_tasks.txt`.

## Screening policy

Use a weak, middle, and strong model. Start at k=1 for all 52. Repeat only
families that show disagreement, unexpected failures, or a possible ability
gradient. Preserve provider and date as cohort metadata. The development
screen chooses candidates; it is not the confirmatory IRT dataset.

Summarize receipts with:

```bash
python3 scripts/summarize_irt_candidate_screen.py jobs/irt-batch8-*
```

Do not fit a 2PL model to one attempt per item. After screening, freeze the
selected tasks and collect repeated attempts across a substantially wider,
older model panel before estimating discrimination and difficulty.
