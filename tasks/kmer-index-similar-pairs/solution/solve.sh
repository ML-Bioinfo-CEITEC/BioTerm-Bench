#!/usr/bin/env bash
set -euo pipefail
mkdir -p /app/output
python3 - <<'PY'
from collections import defaultdict

K, THRESH = 15, 60
seqs, name, buf = {}, None, []
for line in open("/app/data/sequences.fasta"):
    if line.startswith(">"):
        if name:
            seqs[name] = "".join(buf)
        name, buf = line[1:].strip(), []
    else:
        buf.append(line.strip())
if name:
    seqs[name] = "".join(buf)

index = defaultdict(list)
for n, s in seqs.items():
    for km in {s[i:i + K] for i in range(len(s) - K + 1)}:
        index[km].append(n)

shared = defaultdict(int)
for holders in index.values():
    if len(holders) < 2:
        continue
    holders = sorted(holders)
    for i, x in enumerate(holders):
        for y in holders[i + 1:]:
            shared[(x, y)] += 1

rows = sorted((( a, b, c) for (a, b), c in shared.items() if c >= THRESH),
              key=lambda r: (-r[2], r[0], r[1]))
with open("/app/output/similar_pairs.tsv", "w") as fh:
    fh.write("seq_a\tseq_b\tn_shared_kmers\n")
    for a, b, c in rows:
        fh.write(f"{a}\t{b}\t{c}\n")
PY
