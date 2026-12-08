#!/usr/bin/env bash
# Reference solution. It works only from the reads: count canonical 21-mers
# with Jellyfish, then fit the histogram (above the error trough) as a mixture
# of Poisson peaks at c/2 (heterozygous), c (homozygous single-copy) and m*c
# (repeats), choosing c by least squares under the stated constraints
# (diploid, heterozygosity < 3%, mostly single-copy). Genome size is the total
# count of non-error k-mers divided by c.
set -euo pipefail
mkdir -p /app/output /tmp/kmer
for s in A B C; do
    jellyfish count -m 21 -C -s 20M -t 2 -o /tmp/kmer/$s.jf \
        <(zcat /app/data/sample_$s.fastq.gz)
    jellyfish histo -h 100000 /tmp/kmer/$s.jf > /tmp/kmer/$s.histo
done
python3 - <<'PY'
import math
import numpy as np
from scipy.optimize import nnls
from scipy.stats import nbinom

K = 21
MAX_HET = 0.03

def load(p):
    h = {}
    for line in open(p):
        x, n = map(int, line.split())
        h[x] = n
    xmax = max(h)
    return np.array([h.get(i, 0) for i in range(xmax + 1)], dtype=float)

def trough(h):
    for x in range(2, len(h) - 1):
        if h[x] < h[x + 1]:
            return x
    raise SystemExit("no error trough")

def profile(h):
    lo = trough(h)
    best = None
    for c in np.arange(lo + 2, 200, 0.25):
        hi = min(len(h) - 1, int(5.5 * c))
        x = np.arange(lo, hi + 1)
        y = h[lo:hi + 1]
        mults = [0.5, 1, 2, 3, 4, 5]
        # Negative binomial with mild overdispersion around each mean.
        cols = []
        for m in mults:
            mu = m * c
            r = mu / 0.15  # variance = mu * (1 + 0.15)
            cols.append(nbinom.pmf(x, r, r / (r + mu)))
        A = np.array(cols).T
        a, res = nnls(A, y)
        het_pos = a[0] / 2
        hom_pos = sum(ai * m for ai, m in zip(a[1:], mults[1:]))
        repeat_pos = sum(ai * m for ai, m in zip(a[2:], mults[2:]))
        if hom_pos <= 0 or a[1] + het_pos <= repeat_pos:
            continue  # most genome positions must be single-copy
        p = het_pos / (het_pos + hom_pos)
        het = 1 - (1 - p) ** (1 / K)
        if het > MAX_HET:
            continue
        if best is None or res < best[0]:
            best = (res, c, het)
    _, c, het = best
    total = float((np.arange(len(h))[lo:] * h[lo:]).sum())
    return total / c, 100 * het, c

rows = ["sample\tgenome_size\theterozygosity_pct\tkmer_coverage"]
for s in "ABC":
    size, het, cov = profile(load(f"/tmp/kmer/{s}.histo"))
    rows.append(f"{s}\t{size:.0f}\t{het:.3f}\t{cov:.2f}")
open("/app/output/profile.tsv", "w").write("\n".join(rows) + "\n")
print("\n".join(rows))
PY
