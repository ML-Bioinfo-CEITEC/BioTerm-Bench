#!/usr/bin/env bash
set -euo pipefail
mkdir -p /app/output
python3 - <<'PY'
ref, buf = None, []
for line in open("/app/data/reference.fa"):
    if line.startswith(">"):
        continue
    buf.append(line.strip())
ref = "".join(buf)


def normalise(pos, r, a):
    while True:
        if len(r) == 0 or len(a) == 0:
            pos -= 1
            b = ref[pos - 1]
            r, a = b + r, b + a
            continue
        if r[-1] == a[-1] and (len(r) > 1 or len(a) > 1):
            r, a = r[:-1], a[:-1]
            continue
        break
    while len(r) > 1 and len(a) > 1 and r[0] == a[0]:
        pos += 1
        r, a = r[1:], a[1:]
    return pos, r, a


def load(path):
    out = set()
    for line in open(path):
        if line.startswith("#"):
            continue
        f = line.rstrip("\n").split("\t")
        out.add(normalise(int(f[1]), f[3], f[4]))
    return out


A = load("/app/data/callset_a.vcf")
B = load("/app/data/callset_b.vcf")

with open("/app/output/concordance.tsv", "w") as fh:
    fh.write("pos\tref\talt\tstatus\n")
    for k in sorted(A | B):
        st = "shared" if k in A and k in B else ("only_a" if k in A else "only_b")
        fh.write(f"{k[0]}\t{k[1]}\t{k[2]}\t{st}\n")
PY
