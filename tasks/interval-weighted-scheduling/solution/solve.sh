#!/usr/bin/env bash
set -euo pipefail
mkdir -p /app/output
python3 - <<'PY'
import bisect
from collections import defaultdict

per = defaultdict(list)
with open("/app/data/intervals.tsv") as fh:
    next(fh)
    for line in fh:
        chrom, s, e, sc = line.rstrip("\n").split("\t")
        per[chrom].append((int(s), int(e), float(sc)))

with open("/app/output/best_sets.tsv", "w") as fh:
    fh.write("chrom\tn_intervals\tmax_score\n")
    for chrom in sorted(per):
        items = sorted(per[chrom], key=lambda t: (t[1], t[0]))
        ends = [t[1] for t in items]
        best = [0.0] * (len(items) + 1)
        for i, (s, _e, sc) in enumerate(items, start=1):
            j = bisect.bisect_right(ends, s, 0, i - 1)
            best[i] = max(best[i - 1], best[j] + sc)
        fh.write(f"{chrom}\t{len(items)}\t{best[len(items)]:.2f}\n")
PY
