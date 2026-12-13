#!/usr/bin/env python3
"""Grader for umi-directed-adjacency-a.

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
gene01	GATGTTT	60	3	AATGTTT,GATGTTT,GTTGTTT
gene01	TAGGACG	59	3	TAGGACC,TAGGACG,TAGGAGG
gene01	AAACATA	49	3	AAACATA,AAACGTA,AAAGATA
gene02	GCAGTAA	75	3	ACAGTAA,GCACTAA,GCAGTAA
gene02	CAGCCCT	49	2	CAGCACT,CAGCCCT
gene02	AGAGGGT	55	3	AGAAGGT,AGAGGGT,AGTGGGT
gene03	CAGCTGA	63	3	CAGCTGA,CAGCTGG,CATCTGA
gene03	GTGCAGT	43	3	GTACAGT,GTGAAGT,GTGCAGT
gene03	CCTAGCA	41	3	CCTAGCA,CCTATCA,TCTAGCA
gene04	GCGCGCT	66	2	GCGCGCT,GCGCGTT
gene04	TATCGAC	56	2	TATCGAC,TATCGAT
gene04	TCTCGTG	48	3	TATCGTG,TCTCGAG,TCTCGTG
gene05	AGTTGTA	71	3	AGATGTA,AGTTGTA,ATTTGTA
gene05	CACGCAC	57	3	AACGCAC,CACGCAC,CACGCCC
gene05	TGTGGCT	47	3	TGAGGCT,TGCGGCT,TGTGGCT
gene06	CAGACTG	67	3	CAGAATG,CAGACCG,CAGACTG
gene06	CGCCTCA	46	3	CGCCTCA,CGCCTCT,TGCCTCA
gene06	ATCGAAG	47	3	ACCGAAG,AGCGAAG,ATCGAAG
gene07	AACGAAC	64	3	AACGAAC,AACGAAT,AACGTAC
gene07	GACATCC	71	3	GACATCC,GACCTCC,GTCATCC
gene07	TGTGGAC	36	3	TGCGGAC,TGTCGAC,TGTGGAC
gene08	CAAGTTG	67	3	CAAATTG,CAAGTTC,CAAGTTG
gene08	GCGATTA	75	3	GCCATTA,GCGATTA,GCTATTA
gene08	CCGACAC	46	3	CCGACAC,CCGACAG,CCGGCAC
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
