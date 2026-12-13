#!/usr/bin/env bash
set -euo pipefail
mkdir -p /app/output
python3 - <<'PY'
import re
from collections import defaultdict

exons = defaultdict(list)
tx_of = defaultdict(set)
gene_span = {}
for line in open("/app/data/annotation.gtf"):
    if line.startswith("#"):
        continue
    f = line.rstrip("\n").split("\t")
    gene = re.search(r'gene_id "([^"]+)"', f[8]).group(1)
    s, e = int(f[3]), int(f[4])
    if f[2] == "gene":
        gene_span[gene] = (s, e)
    elif f[2] == "exon":
        exons[gene].append((s, e))
        tx_of[gene].add(re.search(r'transcript_id "([^"]+)"', f[8]).group(1))


def merge(intervals):
    out = []
    for s, e in sorted(intervals):
        if out and s <= out[-1][1] + 1:
            out[-1][1] = max(out[-1][1], e)
        else:
            out.append([s, e])
    return out


with open("/app/output/exonic_lengths.tsv", "w") as fh:
    fh.write("gene_id\tn_transcripts\tsummed_exon_len\tmerged_exon_len\tintronic_len\n")
    for gene in sorted(exons):
        flat = exons[gene]
        summed = sum(e - s + 1 for s, e in flat)
        merged = sum(e - s + 1 for s, e in merge(flat))
        gs, ge = gene_span[gene]
        fh.write(f"{gene}\t{len(tx_of[gene])}\t{summed}\t{merged}\t"
                 f"{(ge - gs + 1) - merged}\n")
PY
