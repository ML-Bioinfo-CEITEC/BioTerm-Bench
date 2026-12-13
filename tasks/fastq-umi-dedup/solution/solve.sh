#!/usr/bin/env bash
set -euo pipefail
mkdir -p /app/output
python3 - <<'PY'
from collections import defaultdict

groups = defaultdict(list)
per_umi_reads = defaultdict(int)
with open("/app/data/reads.fastq") as fh:
    while True:
        h = fh.readline()
        if not h:
            break
        seq = fh.readline().strip()
        fh.readline()
        qual = fh.readline().strip()
        name, umi = h[1:].strip().split("_UMI:")
        groups[(umi, seq[:20])].append((name, qual))
        per_umi_reads[umi] += 1

kept = defaultdict(list)
for (umi, _core), members in groups.items():
    best = sorted(members, key=lambda m: (-sum(ord(c) - 33 for c in m[1]) / len(m[1]), m[0]))[0]
    kept[umi].append(best[0])

with open("/app/output/dedup.tsv", "w") as fh:
    fh.write("umi\tn_reads\tn_kept\tkept_ids\n")
    for umi in sorted(kept):
        ids = sorted(kept[umi])
        fh.write(f"{umi}\t{per_umi_reads[umi]}\t{len(ids)}\t{','.join(ids)}\n")
PY
