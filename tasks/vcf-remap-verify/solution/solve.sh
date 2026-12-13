#!/usr/bin/env bash
set -euo pipefail
mkdir -p /app/output
python3 - <<'PY'
COMP = str.maketrans("ACGT", "TGCA")

ref = {}
name = None
buf = []
for line in open("/app/data/new_reference.fa"):
    if line.startswith(">"):
        if name:
            ref[name] = "".join(buf)
        name, buf = line[1:].strip().split()[0], []
    else:
        buf.append(line.strip())
if name:
    ref[name] = "".join(buf)

blocks = []
with open("/app/data/blocks.tsv") as fh:
    next(fh)
    for line in fh:
        oc, os_, oe, nc, ns, strand = line.rstrip("\n").split("\t")
        blocks.append((oc, int(os_), int(oe), nc, int(ns), strand))

out = ["old_chrom\told_pos\tnew_chrom\tnew_pos\tnew_ref\tnew_alt\tstatus"]
for line in open("/app/data/variants.vcf"):
    if line.startswith("#"):
        continue
    f = line.rstrip("\n").split("\t")
    chrom, pos, r, a = f[0], int(f[1]), f[3], f[4]
    hit = None
    for oc, os_, oe, nc, ns, strand in blocks:
        if oc == chrom and os_ <= pos <= oe:
            np_ = ns + (pos - os_) if strand == "+" else ns + (oe - pos)
            hit = (nc, np_, strand)
            break
    if hit is None:
        out.append(f"{chrom}\t{pos}\t.\t.\t.\t.\tunmapped")
        continue
    nc, np_, strand = hit
    lifted_ref = r if strand == "+" else r.translate(COMP)
    lifted_alt = a if strand == "+" else a.translate(COMP)
    actual = ref[nc][np_ - 1]
    status = "mapped" if actual == lifted_ref else "ref_mismatch"
    out.append(f"{chrom}\t{pos}\t{nc}\t{np_}\t{actual}\t{lifted_alt}\t{status}")

open("/app/output/remapped.tsv", "w").write("\n".join(out) + "\n")
PY
