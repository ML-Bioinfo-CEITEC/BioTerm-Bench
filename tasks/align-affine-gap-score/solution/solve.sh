#!/usr/bin/env bash
set -euo pipefail
mkdir -p /app/output
python3 - <<'PY'
MATCH, MISMATCH, OPEN, EXTEND, LINEAR = 2, -3, 10, 1, 4
NEG = float("-inf")

seqs, name, buf = {}, None, []
for line in open("/app/data/pairs.fasta"):
    if line.startswith(">"):
        if name:
            seqs[name] = "".join(buf)
        name, buf = line[1:].strip(), []
    else:
        buf.append(line.strip())
if name:
    seqs[name] = "".join(buf)


def affine(x, y):
    n, m = len(x), len(y)
    M = [[NEG] * (m + 1) for _ in range(n + 1)]
    X = [[NEG] * (m + 1) for _ in range(n + 1)]
    Y = [[NEG] * (m + 1) for _ in range(n + 1)]
    M[0][0] = 0
    for i in range(1, n + 1):
        X[i][0] = -OPEN - EXTEND * i
    for j in range(1, m + 1):
        Y[0][j] = -OPEN - EXTEND * j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            s = MATCH if x[i - 1] == y[j - 1] else MISMATCH
            M[i][j] = max(M[i - 1][j - 1], X[i - 1][j - 1], Y[i - 1][j - 1]) + s
            X[i][j] = max(M[i - 1][j] - OPEN - EXTEND, X[i - 1][j] - EXTEND,
                          Y[i - 1][j] - OPEN - EXTEND)
            Y[i][j] = max(M[i][j - 1] - OPEN - EXTEND, Y[i][j - 1] - EXTEND,
                          X[i][j - 1] - OPEN - EXTEND)
    return int(max(M[n][m], X[n][m], Y[n][m]))


def linear(x, y):
    n, m = len(x), len(y)
    prev = [-LINEAR * j for j in range(m + 1)]
    for i in range(1, n + 1):
        cur = [-LINEAR * i] + [0] * m
        for j in range(1, m + 1):
            s = MATCH if x[i - 1] == y[j - 1] else MISMATCH
            cur[j] = max(prev[j - 1] + s, prev[j] - LINEAR, cur[j - 1] - LINEAR)
        prev = cur
    return int(prev[m])


with open("/app/output/alignment_scores.tsv", "w") as fh:
    fh.write("pair_id\tlen_a\tlen_b\tscore_affine\tscore_linear\n")
    for p in range(1, 6):
        a, b = seqs[f"pair{p}_a"], seqs[f"pair{p}_b"]
        fh.write(f"pair{p}\t{len(a)}\t{len(b)}\t{affine(a, b)}\t{linear(a, b)}\n")
PY
