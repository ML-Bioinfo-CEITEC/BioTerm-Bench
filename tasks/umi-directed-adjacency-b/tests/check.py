#!/usr/bin/env python3
"""Grader for umi-directed-adjacency-b.

The expected answer is embedded here rather than mounted from ../gold: Harbor
uploads tests/ only at verification time, so nothing in this file is visible to
the agent while it works.
"""
from __future__ import annotations

import sys
from pathlib import Path

OUT = Path("/app/output/result.tsv")

EXPECTED = """\
gene	representative_umi	read_count	raw_umis	members
gene01	GACTAACG	75	4	GACTAACG,GACTAAGG,GACTAGCG,GGCTAACG
gene01	CTGCATCG	56	3	CTACATCG,CTGCATCG,GTGCATCG
gene01	GGCAAGGG	31	4	CGCAAGGG,GGCAAGAG,GGCAAGGG,GGCTAGGG
gene02	GCGAAAAG	61	4	GCGAAAAG,GCGAACAG,GCGAGAAG,GCGTAAAG
gene02	GGTTTCGT	57	3	GGTGTCGT,GGTTTCGT,GTTTTCGT
gene02	TTGTGCCA	57	4	GTGTGCCA,TCGTGCCA,TTGAGCCA,TTGTGCCA
gene03	CATTACGC	49	4	CATTACGC,CATTAGGC,CATTATGC,TATTACGC
gene03	TACTAAAG	45	4	CACTAAAG,TACTAAAG,TACTAACG,TACTAATG
gene03	CCTGCTGA	32	2	CCTGCTCA,CCTGCTGA
gene03	CCTGCTGG	13	1	CCTGCTGG
gene04	CCTGCATA	78	4	CCTCCATA,CCTGCATA,CCTGCGTA,TCTGCATA
gene04	CTAAACCG	62	3	CTAAACCC,CTAAACCG,CTAAACTG
gene04	ATGAAAGC	52	4	AAGAAAGC,ATGAAAGC,ATGAACGC,ATGTAAGC
gene05	GACTGCTT	67	4	CACTGCTT,GACTGCTG,GACTGCTT,GCCTGCTT
gene05	CGATCTCG	61	4	AGATCTCG,CGATCTCG,CGATCTCT,CGGTCTCG
gene05	CTTAAGAC	65	4	CCTAAGAC,CTTAACAC,CTTAAGAA,CTTAAGAC
gene06	TTCAGGTC	83	4	TTAAGGTC,TTCACGTC,TTCAGGCC,TTCAGGTC
gene06	AAGTGACA	71	4	AAATGACA,AAGTCACA,AAGTGACA,AGGTGACA
gene06	CCGAAAGG	79	4	CCCAAAGG,CCGAAAGG,CCGATAGG,GCGAAAGG
gene07	TAAATCGG	84	4	TAAATCAG,TAAATCGA,TAAATCGG,TTAATCGG
gene07	GTTTCACC	55	4	GTGTCACC,GTTTCACA,GTTTCACC,GTTTCACG
gene07	CCGTGCAG	44	4	CCGGGCAG,CCGTGCAG,CCGTGCTG,TCGTGCAG
gene08	GTCTCGGA	68	4	GCCTCGGA,GTCTCGCA,GTCTCGGA,TTCTCGGA
gene08	GATCCTGG	53	4	GACCCTGG,GAGCCTGG,GATCCTGG,GCTCCTGG
gene08	GCAATAAG	39	4	ACAATAAG,GCAATAAG,GCAATACG,GCACTAAG
gene09	GGGATTCA	65	4	GGGATCCA,GGGATTAA,GGGATTCA,GGGATTCT
gene09	ACGCCGCC	41	4	ACGACGCC,ACGCAGCC,ACGCCGCC,ACTCCGCC
gene09	GCGACTCC	27	2	GCGACTAC,GCGACTCC
gene09	ACGACTCC	14	1	ACGACTCC
gene09	GCGACCCC	12	1	GCGACCCC
gene10	TTTGTGCG	48	3	TTTCTGCG,TTTGTGCG,TTTTTGCG
gene10	CTATCGAC	50	3	CTACCGAC,CTATCCAC,CTATCGAC
gene10	CATTACCC	48	4	AATTACCC,CATTACAC,CATTACCC,CATTATCC
"""


def fail(msg: str) -> None:
    print(f"FAIL: {msg}", file=sys.stderr)
    sys.exit(1)


def rows(text: str) -> list[list[str]]:
    out = []
    for line in text.replace("\r\n", "\n").split("\n"):
        if not line.strip():
            continue
        out.append(line.rstrip("\n").split("\t"))
    return out


def main() -> None:
    if not OUT.is_file():
        fail(f"missing {OUT}")
    got = rows(OUT.read_text())
    want = rows(EXPECTED)
    if not got:
        fail("output is empty")
    if got[0] != want[0]:
        fail(f"header must be {want[0]}; got {got[0]}")
    if len(got) != len(want):
        fail(f"expected {len(want) - 1} data rows, got {len(got) - 1}")
    ncol = len(want[0])
    for i, (g, w) in enumerate(zip(got[1:], want[1:]), start=2):
        if len(g) != ncol:
            fail(f"line {i}: expected {ncol} tab-separated columns, got {len(g)}")
        for j, (gv, wv) in enumerate(zip(g, w)):
            col = want[0][j]
            try:
                wf = float(wv)
            except ValueError:
                if gv != wv:
                    fail(f"line {i} column {col}: actual={gv} gold={wv}")
                continue
            try:
                gf = float(gv)
            except ValueError:
                fail(f"line {i} column {col}: actual={gv} is not numeric, gold={wv}")
            if abs(gf - wf) > max(5e-05, 1e-08 * abs(wf)):
                fail(f"line {i} column {col}: actual={gv} gold={wv}")
    print("ok")


main()
