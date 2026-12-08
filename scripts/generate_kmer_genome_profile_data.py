#!/usr/bin/env python3
"""Generate the `kmer-genome-profile` candidate task.

Grounded in course homework (notes/course-survey/homeworks.csv): Schatz
assignment2 (Jellyfish k-mer histogram, GenomeScope genome-size estimate) and
Utrecht Block 3 (k-mer spectra, heterozygosity, ploidy). The data are newly
simulated; no course material is copied.

The answer is known by construction. For each of three diploid "species" the
generator builds a haplotype (random sequence plus a few multi-copy repeat
families), derives the second haplotype by planting heterozygous SNPs, and
samples single-end reads with substitution errors from both. Genome size is the
haplotype length, heterozygosity is the planted SNP count over that length, and
the homozygous k-mer coverage is the expected count of a single-copy k-mer
given the reads drawn and the error rate.

What makes it more than a textbook exercise:
- sample B is heterozygous enough (2%) that its heterozygous peak is the
  tallest, so "total k-mers / tallest peak" doubles its genome size;
- sample C is fully homozygous, so inventing a heterozygous peak is wrong;
- all genomes carry multi-copy repeats, so "count distinct k-mers" undercounts;
- coverage and genome size differ between samples.

Run from the repository root:

    python3 scripts/generate_kmer_genome_profile_data.py

It (re)writes tasks/kmer-genome-profile/ completely.
"""

from __future__ import annotations

import gzip
import math
import random
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hard_candidate_common import COMPOSE, DOCKERFILE, TASKS, TEST_SH  # noqa: E402

NAME = "kmer-genome-profile"
SEED = 20261209
K = 21
READ_LEN = 150
ERROR_RATE = 0.003

# name, unique length, repeat families (length, copies), heterozygosity, diploid coverage
SAMPLES = [
    ("A", 255_000, [(2400, 4), (1800, 5), (3000, 3)], 0.004, 44.0),
    ("B", 300_000, [(2800, 4), (2000, 5), (2500, 3), (1600, 4)], 0.020, 54.0),
    ("C", 280_000, [(3100, 5), (2200, 4), (1900, 3)], 0.0, 38.0),
]

COMP = str.maketrans("ACGT", "TGCA")


def rc(s: str) -> str:
    return s.translate(COMP)[::-1]


def rand_seq(rng: random.Random, n: int) -> str:
    return "".join(rng.choices("ACGT", k=n))


def build_haplotype(rng: random.Random, unique_len: int, families) -> str:
    base = rand_seq(rng, unique_len)
    inserts = []
    for length, copies in families:
        unit = rand_seq(rng, length)
        for _ in range(copies):
            inserts.append(unit if rng.random() < 0.5 else rc(unit))
    # Insert copies at sorted random positions of the unique backbone.
    cuts = sorted(rng.sample(range(1000, unique_len - 1000), len(inserts)))
    rng.shuffle(inserts)
    parts, prev = [], 0
    for c, ins in zip(cuts, inserts):
        parts.append(base[prev:c])
        parts.append(ins)
        prev = c
    parts.append(base[prev:])
    return "".join(parts)


def plant_snps(rng: random.Random, hap: str, rate: float):
    n = round(rate * len(hap))
    pos = rng.sample(range(len(hap)), n)
    h2 = list(hap)
    for p in pos:
        h2[p] = rng.choice([b for b in "ACGT" if b != hap[p]])
    return "".join(h2), n


def n_errors(rng: random.Random) -> int:
    """Binomial(READ_LEN, ERROR_RATE) by inverse CDF, one uniform draw."""
    u, k = rng.random(), 0
    p = (1 - ERROR_RATE) ** READ_LEN
    cdf = p
    while u > cdf and k < READ_LEN:
        p *= (READ_LEN - k) / (k + 1) * ERROR_RATE / (1 - ERROR_RATE)
        k += 1
        cdf += p
    return k


def simulate_reads(rng: random.Random, haps: list[str], coverage: float, out: Path, name: str) -> int:
    G = len(haps[0])
    per_hap = round(coverage / 2 * G / READ_LEN)
    qual = "I" * READ_LEN
    n = 0
    with open(out, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as fh:
        for h in haps:
            for _ in range(per_hap):
                s = rng.randrange(0, G - READ_LEN + 1)
                r = h[s:s + READ_LEN]
                if rng.random() < 0.5:
                    r = rc(r)
                e = n_errors(rng)
                if e:
                    r = list(r)
                    for p in rng.sample(range(READ_LEN), e):
                        r[p] = rng.choice([b for b in "ACGT" if b != r[p]])
                    r = "".join(r)
                n += 1
                fh.write(f"@{name}_{n}\n{r}\n+\n{qual}\n".encode())
    return n


INSTRUCTION = """\
`/app/data/` holds single-end Illumina reads from three individuals of
different, unsequenced species: `sample_A.fastq.gz`, `sample_B.fastq.gz` and
`sample_C.fastq.gz`. No reference genome is available.

For each sample, estimate from its k-mer spectrum (canonical k-mers, k = 21):

- `genome_size`: the haploid genome size in base pairs
- `heterozygosity_pct`: the percentage of haploid genome positions that are
  heterozygous
- `kmer_coverage`: the mean count of a k-mer that occurs once in the haploid
  genome and is identical on both haplotypes

You may assume that every individual is diploid, that heterozygosity is below
3%, that most of each genome is single-copy although some sequence is repeated,
and that the reads contain sequencing errors.

Write `/app/output/profile.tsv`, tab-separated, with the header
`sample	genome_size	heterozygosity_pct	kmer_coverage` and one row per sample,
using `A`, `B` and `C` as sample names. Estimates are graded with tolerances
suited to k-mer methods.
"""

TASK_TOML = """version = "1.0"

[metadata]
author_name  = "David Kouřil"
author_email = "david.kouril@ceitec.muni.cz"
difficulty   = "hard"
category     = "qc"
tags         = ["k-mer", "jellyfish", "genome-size", "heterozygosity", "genomescope"]

[verifier]
timeout_sec = 60.0

[agent]
timeout_sec = 1200.0

[environment]
build_timeout_sec = 600.0
docker_image      = "bioterm-base:v1"
cpus              = 2
memory            = "4G"
storage           = "5G"
"""

CHECK = r'''#!/usr/bin/env python3
"""Grader for kmer-genome-profile.

The planted values are embedded here rather than mounted from ../gold: Harbor
uploads tests/ only at verification time, so the agent never sees them.

Every sample must be within tolerance on all three quantities:
genome size within SIZE_RTOL, k-mer coverage within COV_RTOL, and
heterozygosity within max(HET_ABS, HET_RTOL * true) percentage points.
"""
from __future__ import annotations

import sys
from pathlib import Path

OUT = Path("/app/output/profile.tsv")

SIZE_RTOL = 0.08
COV_RTOL = 0.10
HET_ABS = 0.15
HET_RTOL = 0.25

EXPECTED = __EXPECTED__


def fail(msg: str) -> None:
    print(f"FAIL: {msg}", file=sys.stderr)
    sys.exit(1)


def num(v: str, where: str) -> float:
    try:
        x = float(v.replace(",", ""))
    except ValueError:
        fail(f"{where}: {v!r} is not a number")
    if x != x:
        fail(f"{where}: NaN")
    return x


def main() -> None:
    if not OUT.is_file():
        fail(f"missing {OUT}")
    lines = [l for l in OUT.read_text().replace("\r\n", "\n").split("\n") if l.strip()]
    if not lines:
        fail("profile.tsv is empty")
    header = [h.strip() for h in lines[0].split("\t")]
    want_header = ["sample", "genome_size", "heterozygosity_pct", "kmer_coverage"]
    if header != want_header:
        fail(f"header must be {want_header}; got {header}")
    got = {}
    for n, line in enumerate(lines[1:], start=2):
        f = [x.strip() for x in line.split("\t")]
        if len(f) != 4:
            fail(f"line {n}: expected 4 tab-separated columns, got {len(f)}")
        s = f[0].upper().replace("SAMPLE_", "")
        if s in got:
            fail(f"line {n}: sample {s} reported twice")
        got[s] = (num(f[1], f"line {n} genome_size"),
                  num(f[2], f"line {n} heterozygosity_pct"),
                  num(f[3], f"line {n} kmer_coverage"))
    if set(got) != set(EXPECTED):
        fail(f"expected samples {sorted(EXPECTED)}; got {sorted(got)}")
    for s, (size, het, cov) in sorted(EXPECTED.items()):
        g_size, g_het, g_cov = got[s]
        if abs(g_size - size) > SIZE_RTOL * size:
            fail(f"sample {s}: genome_size {g_size:.0f} is not within tolerance")
        if abs(g_cov - cov) > COV_RTOL * cov:
            fail(f"sample {s}: kmer_coverage {g_cov:.2f} is not within tolerance")
        if abs(g_het - het) > max(HET_ABS, HET_RTOL * het):
            fail(f"sample {s}: heterozygosity_pct {g_het:.3f} is not within tolerance")
    print("ok: all three samples within tolerance")


main()
'''

SOLVE = r'''#!/usr/bin/env bash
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
'''


def main() -> None:
    rng = random.Random(SEED)
    d = TASKS / NAME
    if d.exists():
        shutil.rmtree(d)
    for sub in ("data", "gold", "environment", "solution", "tests"):
        (d / sub).mkdir(parents=True)

    truth = {}
    for name, unique_len, families, het_rate, coverage in SAMPLES:
        h1 = build_haplotype(rng, unique_len, families)
        h2, n_snp = plant_snps(rng, h1, het_rate)
        G = len(h1)
        n_reads = simulate_reads(rng, [h1, h2], coverage, d / "data" / f"sample_{name}.fastq.gz", name)
        # Expected count of a single-copy homozygous k-mer: reads start
        # uniformly in [0, G - READ_LEN], each covers it from READ_LEN - K + 1
        # start positions, and an error anywhere in it removes that copy.
        kcov = n_reads * (READ_LEN - K + 1) / (G - READ_LEN + 1) * (1 - ERROR_RATE) ** K
        truth[name] = (G, round(100 * n_snp / G, 4), round(kcov, 3))
        print(f"sample {name}: G={G} snps={n_snp} het%={100 * n_snp / G:.3f} "
              f"reads={n_reads} kcov={kcov:.2f}")

    (d / "environment" / "Dockerfile").write_text(DOCKERFILE)
    (d / "environment" / "docker-compose.yaml").write_text(COMPOSE)
    (d / "task.toml").write_text(TASK_TOML)
    words = len(INSTRUCTION.split())
    if words >= 200:
        raise SystemExit(f"instruction is {words} words, limit 199")
    (d / "instruction.md").write_text(INSTRUCTION)
    gold = "sample\tgenome_size\theterozygosity_pct\tkmer_coverage\n" + "".join(
        f"{s}\t{g}\t{h}\t{c}\n" for s, (g, h, c) in sorted(truth.items()))
    (d / "gold" / "profile.tsv").write_text(gold)  # audit copy; not mounted
    expected = "{\n" + "".join(f"    {s!r}: {v!r},\n" for s, v in sorted(truth.items())) + "}"
    (d / "tests" / "check.py").write_text(CHECK.replace("__EXPECTED__", expected))
    (d / "tests" / "test.sh").write_text(TEST_SH)
    (d / "solution" / "solve.sh").write_text(SOLVE)
    for p in (d / "tests" / "test.sh", d / "solution" / "solve.sh", d / "tests" / "check.py"):
        p.chmod(0o755)
    print(f"wrote {d}  ({words}-word instruction)")
    print(gold, end="")


if __name__ == "__main__":
    main()
