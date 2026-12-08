#!/usr/bin/env python3
"""Grader for assembly-vs-reference-sv.

The expected events are embedded here rather than mounted from ../gold: Harbor
uploads tests/ only at verification time, so the agent never sees them.

An answer passes when its events match the planted ones one-to-one: same type,
both breakpoints within BP_TOL bases, length within LEN_RTOL, no extra and no
missing events, and every inserted sequence at least MIN_IDENTITY identical to
the planted one. Row order, type case and trailing whitespace do not matter.
"""
from __future__ import annotations

import sys
from pathlib import Path

SVS = Path("/app/output/svs.tsv")
INS_FA = Path("/app/output/insertions.fasta")

BP_TOL = 25
LEN_RTOL = 0.10
MIN_IDENTITY = 0.95

EXPECTED = [
    ('DEL', 30227, 31046, 820, None),
    ('INS', 56190, 56190, 640, 'CCTACCCATACTGTAACTCGTGACCGGAGAAAAGGTAGTTTTCAGGCCTCTGATCAATTGGACGACCGCGGTGACGCGTGGCTTGACACGAAATCCGCTTTCAAATGCAAACGACCCCGACTACAGAGGGTCCTCTAACGCTTGTTATTCTGGTCAGGTATACAGGGATCCGCGCGCCTAAGATTAAAGCTTAGGTGTGGAGTACTATTATGAAAGGTAGTGGTTCAACGCCAATCGGTTACCTCCTTACACAATGGGTCTTATCGCACTTGTTTACCGCCTATAGTTGCCGGTCAGTCTCCAGTTATAGTACCCTTGGCGAAGCTCCGTGACTAAGACGAAGTCCGTTCTATTGCCTTGCTCGGTACTCGCGTACTAGAGGTTGTTCACCATCGTCTATTGCCGTAGGCCTCCTAGTTTCCTGTGCCAAATGTCATCAACGGGTCTGCAACACCCGTATGCGGCCACGAGATAAAGTCAAATGGGCACAGTGTCTACCCAGCGTTTTTTGAGAATACCTCCCCTTTAGGCCACAAATGCCGCTGATGAAAAAAACACTAAATCGACCCGTGTCTTCATTCCTTTTAATGAAAAACACTCGTGTCTCGTGACTATTCTCGGTACCTGTCCTTATGCAAAA'),
    ('INV', 98071, 99600, 1530, None),
    ('DUP', 148429, 150298, 1870, None),
    ('DEL', 187444, 190593, 3150, None),
    ('INV', 226558, 230767, 4210, None),
    ('INS', 277257, 277257, 2380, 'CGGTTTTCGATGGCTCACATGCAATCGGCAGCCCCGCCTTACGTATCTTCGTTACAATACAGGCCTTCATCGACAGAGGTCGAAAGCGGCCAAGAGATGTACGGGTATAATATACGCTAATGATAGCACAAGATTTTCTACTGGCAACTCTGGTACCTACGACCAGACTGGCCCAAGCCAAGTGGACCGCCTGTGGCTGAATAGTGTTAGCGACTTCCTCGCCCAACTTGTGTCGATGTAGGATTATCGCGGGAGGCCACCGGATTCGTTTGGTAAATATCCACGGCCAATAGACATAGATACACCCTATGGTGTCTTATAGTAGTTATCGCATCTAGCAAAGCTTAGGTAGAGGCTTACAACTAAAAATCTCCTGCTGGACGCTACACGGGACCATATACCTCCTTCGACGGTAAGACAATGTCTCAAGGCTCTTTTAGATAACATACTCTTGGAGTTGCAATCTGCAGGGCGGTCAACCTCCCTTTACCATATCCGGAATCCTGAGCAAGCTTAAATCCTCGTGCTAATTAGGAGTTGTTGCATCCCCTGCCCTCTCCAATCCCAGGTCCGCAGTAGCTAGTGACAGAGGAGTGGAAAAAACCCTTCCAATGAGTGCAAACGTGATTCGCTAACTAAGCATGCAGAAGCTTGATTACAGACACCGGCGGTCCAAGGACATAAACAGTCGCTCTGTTATGTAGAACATTTAACGGTGTTGGCCGGACGAATAGAGAGCTCCCGTTAACTGTCTCGCGCGTCATCTACGCTATGAATAGCGATTATTTGAAAGTTCGGCAGAATACTACGTTAATGAGACGGCATGTAGCTTAGTAACTATAATCCTTTCGGTCGACACCCCCAGACTCGAACCTGATGACACGCGATACATCGTCGTTGACGCCGTGTTTCGATGGTGCTACAAGAGTTGTTCTACCGGGCTGTAGTTCGGATCAACGTTACACTTCAACGCTGGCCCCGTCTTAAAAACTGCTCTAACCCATAGGCGTGGCGATATCATTGATTCCGTTGCGACAAGAGTGTGGGCTATCATACACTTTCTTACGGATGGCTATATTAGGTCGATGGCCGGTCTCTTAAAACTAGTAAGAGTAGCTGGCCATTTGGATCGCAGGGACTGTGCGACTACTCGACCTTCAGATCCCACAAGCTGTGTGCAAAACGCAGCCCCACCTTTTCGACGTGTGATTAACAATTTTGGTCTGCCCGTCCGACTTGAGGGGCATCTTTAAAATCTGGCAACGGCTCTTTACGCCCACAATTGTTGTTCCTGTCATCTTGGGCCGTCTAGGAAAACACTAGTCCCGGCGACCACATCTGGGCTATCAACAGAACTGCTACCGTTGTGTTTAATTTAAAATGGACCTAACTAGCCTGAGCGTTAACGTGTATTCTGGCAGGAACAAGACGATTTAAATGTCCGTCTTATCAATTGAGTCCAACTCAATAATCCGGTATTGGAGGCTCAGTGGCCTCTCGGCGAGTGGCATGCATAGACACCAGTGTAAATATGCGACGGTGTGCGAGATTGTGTCACATGTAGATCCAGATCTCTTTTTTTCAACCGAACCCATGAACCCATAAGGAGTAATTAATTGGAAATTCTGTAACTGACCCGGTATCCATATAATCAAATGCCCCGATTGCTACCGCTACACCTAAATGAAGAAATTCATTTCGGCCTGTGTTCGCTGACCTCCTGGGCTAGACATAGGACATGTATCAGTTCACAGATAAGCGGTGAAGGGCGGCCATTCTACATTCATCCTAATGCGATAGTCAGCGGATGAGATCATCTATGCCTGGGTGTCAGAATCTCACCTGGGTTTCTCGACTCGTATCACGGAGTCAAAGCCGTTCCCTGGACGAGGCACACTGGTGTTATCTCTAAACGGCATTGCGCGCTCATGAACAAAAGACGATTTTATATGATAATGGAACGCCGCTAAGCTACGAAGGCGGTTTTGATGACTCCAAGACGTCGGCTCTCCCTACAGCGCAGATTAAGTGCAGCGAAGAGCTATACATACAAGTCAACTGAAGCGGCCTTCCTGCTATGCATCCATGGCAGGAGATCCACGTGGTAATGCACCCGGTTGTGATAGGATGTTACTAGAACGCACGGATCCACGGGACTCAAGTCGCTAAGGACATCGTTCCCGTGCCTGCAGACAAGGCCAAGCTAGGCGTGACCATAAGTTTTGAGCATACTTATCATCCAATCGTGAAACGTAATGAACGATTGTCTACTGTGAAAAGGACCTGGGGCTATGGGCTGGCCAATCGTGGAGGCACAGAGATCGAGACATTGGGGCGTCGATGCAAGGATATTCTCACATTTATCTTTTTATAGGGTTCG'),
]


def fail(msg: str) -> None:
    print(f"FAIL: {msg}", file=sys.stderr)
    sys.exit(1)


def as_int(v: str, where: str) -> int:
    try:
        f = float(v)
    except ValueError:
        fail(f"{where}: {v!r} is not a number")
    if f != int(f):
        fail(f"{where}: {v!r} is not an integer coordinate")
    return int(f)


def read_svs() -> list[dict]:
    if not SVS.is_file():
        fail(f"missing {SVS}")
    lines = [l for l in SVS.read_text().replace("\r\n", "\n").split("\n") if l.strip()]
    if not lines:
        fail("svs.tsv is empty")
    header = [h.strip() for h in lines[0].split("\t")]
    if header != ["type", "ref_start", "ref_end", "length"]:
        fail(f"svs.tsv header must be type, ref_start, ref_end, length; got {header}")
    out = []
    for n, line in enumerate(lines[1:], start=2):
        f = [x.strip() for x in line.split("\t")]
        if len(f) != 4:
            fail(f"svs.tsv line {n}: expected 4 tab-separated columns, got {len(f)}")
        t = f[0].upper()
        if t not in {"DEL", "INS", "INV", "DUP"}:
            fail(f"svs.tsv line {n}: unknown type {f[0]!r}")
        out.append(dict(type=t, start=as_int(f[1], f"line {n} ref_start"),
                        end=as_int(f[2], f"line {n} ref_end"),
                        length=as_int(f[3], f"line {n} length"), raw_start=f[1]))
    return out


def read_fasta(p: Path) -> dict[str, str]:
    if not p.is_file():
        fail(f"missing {p}")
    recs, name = {}, None
    for line in p.read_text().split("\n"):
        line = line.strip()
        if not line:
            continue
        if line.startswith(">"):
            name = line[1:].split()[0] if line[1:].split() else ""
            if name in recs:
                fail(f"insertions.fasta: duplicate record {name}")
            recs[name] = []
        elif name is None:
            fail("insertions.fasta: sequence before the first header")
        else:
            recs[name].append(line.upper())
    return {k: "".join(v) for k, v in recs.items()}


def identity(a: str, b: str) -> float:
    """1 - edit distance / longer length, by banded dynamic programming."""
    if not a or not b:
        return 0.0
    band = abs(len(a) - len(b)) + 64
    INF = 10 ** 9
    prev = {j: j for j in range(0, min(len(b), band) + 1)}
    for i in range(1, len(a) + 1):
        cur = {}
        lo, hi = max(0, i - band), min(len(b), i + band)
        for j in range(lo, hi + 1):
            if j == 0:
                cur[j] = i
                continue
            best = prev.get(j - 1, INF) + (a[i - 1] != b[j - 1])
            best = min(best, prev.get(j, INF) + 1, cur.get(j - 1, INF) + 1)
            cur[j] = best
        prev = cur
    d = prev.get(len(b), INF)
    return 1.0 - d / max(len(a), len(b))


def main() -> None:
    got = read_svs()
    want = [dict(type=t, start=s, end=e, length=n, seq=q) for t, s, e, n, q in EXPECTED]
    used = set()
    pairs = []
    for w in want:
        hit = None
        for i, g in enumerate(got):
            if i in used or g["type"] != w["type"]:
                continue
            if abs(g["start"] - w["start"]) > BP_TOL or abs(g["end"] - w["end"]) > BP_TOL:
                continue
            if abs(g["length"] - w["length"]) > LEN_RTOL * w["length"]:
                continue
            hit = i
            break
        if hit is None:
            fail(f"no reported event matches a planted {w['type']} near reference position {w['start']}")
        used.add(hit)
        pairs.append((w, got[hit]))
    if len(got) != len(want):
        extra = [g for i, g in enumerate(got) if i not in used]
        e = extra[0]
        fail(f"expected {len(want)} events, got {len(got)}; first unmatched: "
             f"{e['type']} {e['start']}-{e['end']} ({e['length']} bp)")

    fa = read_fasta(INS_FA)
    n_ins = sum(1 for g in got if g["type"] == "INS")
    if len(fa) != n_ins:
        fail(f"insertions.fasta: expected {n_ins} records, got {len(fa)}")
    for w, g in pairs:
        if w["type"] != "INS":
            continue
        name = f"INS_{g['raw_start']}"
        alt = f"INS_{g['start']}"
        seq = fa.get(name, fa.get(alt))
        if seq is None:
            fail(f"insertions.fasta: no record named {alt}")
        ident = identity(seq, w["seq"])
        if ident < MIN_IDENTITY:
            fail(f"insertions.fasta: {alt} does not match the inserted sequence "
                 f"(identity {ident:.3f})")
    print(f"ok: {len(want)} events matched")


main()
