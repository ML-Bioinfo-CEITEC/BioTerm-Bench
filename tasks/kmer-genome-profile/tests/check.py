#!/usr/bin/env python3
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

EXPECTED = {
    'A': (282600, 0.3999, 35.821),
    'B': (335100, 2.0, 43.958),
    'C': (310000, 0.0, 30.935),
}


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
