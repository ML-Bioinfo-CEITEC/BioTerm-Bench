#!/usr/bin/env python3
"""Grader for umi-directed-adjacency-c.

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
gene01	TACCGACAC	83	5	AACCGACAC,TACCCACAC,TACCGACAC,TACCGACAG,TACCGACTC
gene01	GATTGTGGG	69	5	GATTGCGGG,GATTGTGCG,GATTGTGGG,GATTGTGGT,GGTTGTGGG
gene01	TCAAAGGTT	58	5	CCAAAGGTT,TCAAAGGCT,TCAAAGGTT,TCAAAGTTT,TCAAATGTT
gene02	ACCGACATC	55	5	ACCGAAATC,ACCGACAAC,ACCGACATA,ACCGACATC,ACCGACGTC
gene02	GATCAGTCC	52	4	GAGCAGTCC,GATCAGTCC,GATCAGTGC,GATCGGTCC
gene02	TCGGCAGAG	38	3	TCGACAGAG,TCGGCAGAG,TCGGCAGTG
gene02	GATCAGCCC	14	1	GATCAGCCC
gene02	TCGGCATAG	14	1	TCGGCATAG
gene03	ATCGCCGCT	72	5	ATCGCCACT,ATCGCCGCT,ATCGCCTCT,ATCGGCGCT,ATGGCCGCT
gene03	AATAACGTT	77	5	AAAAACGTT,AATAACCTT,AATAACGGT,AATAACGTT,AATATCGTT
gene03	GGTAGGGAT	52	5	GGTAGAGAT,GGTAGGGAT,GGTAGGTAT,GGTTGGGAT,TGTAGGGAT
gene04	ATCAACTGA	98	5	ATAAACTGA,ATCAACTGA,ATCAACTGC,ATCTACTGA,ATTAACTGA
gene04	TATGGCGTC	94	5	GATGGCGTC,TAAGGCGTC,TATGGCGTC,TATGGTGTC,TATGTCGTC
gene04	GCTAAGACC	60	5	GCAAAGACC,GCGAAGACC,GCTAAGACA,GCTAAGACC,GCTACGACC
gene05	CCCGCAGGG	97	5	CCAGCAGGG,CCCGCAGGA,CCCGCAGGG,CCCGTAGGG,CCCTCAGGG
gene05	GACTGCTTT	67	5	GACGGCTTT,GACTGCTAT,GACTGCTTT,GACTGTTTT,TACTGCTTT
gene05	TGATTAACT	64	5	GGATTAACT,TGAGTAACT,TGATTAACG,TGATTAACT,TGATTGACT
gene06	GCCTTATCA	67	5	GCATTATCA,GCCTTAACA,GCCTTATCA,GCCTTGTCA,GCGTTATCA
gene06	TGCCCACGT	69	5	AGCCCACGT,TGCCCACCT,TGCCCACGT,TGCCCGCGT,TGCCGACGT
gene06	TGCCAAAAA	65	4	TGCAAAAAA,TGCCAAAAA,TGCCAAAAG,TGCCATAAA
gene07	GCCTCACTT	83	5	GCCTAACTT,GCCTCACTA,GCCTCACTT,GCCTCAGTT,GCCTCCCTT
gene07	CTCATAGGT	31	3	ATCATAGGT,CTAATAGGT,CTCATAGGT
gene07	GAAACTCAT	45	5	GAAACCCAT,GAAACTCAT,GAAACTCTT,GAAACTGAT,GTAACTCAT
gene07	CACATAGGT	14	1	CACATAGGT
gene07	CTCCTAGGT	13	1	CTCCTAGGT
gene08	CGACTCAGT	90	5	CGAATCAGT,CGACTCAGT,CGACTCCGT,CGACTCGGT,CTACTCAGT
gene08	CTCAAAGTC	77	5	CTCAAAGGC,CTCAAAGTC,CTCATAGTC,CTCGAAGTC,GTCAAAGTC
gene08	GGGGAACCA	44	4	GGGGAACCA,GGGGAACCC,GGGGAATCA,GGGGATCCA
gene08	GGGGAACAA	14	1	GGGGAACAA
gene09	AGAGGTCTG	95	5	AGAGGGCTG,AGAGGTATG,AGAGGTCTG,AGATGTCTG,CGAGGTCTG
gene09	TATATTCTC	93	5	AATATTCTC,CATATTCTC,TATATTCAC,TATATTCTC,TATATTGTC
gene09	CGCCCAACT	81	5	CGCCCAAAT,CGCCCAACT,CGCCCACCT,CGCCCATCT,CGGCCAACT
gene10	TTCACATAT	72	5	ATCACATAT,TTCACATAA,TTCACATAT,TTCACGTAT,TTCGCATAT
gene10	GATGGAACG	70	5	CATGGAACG,GATGGAAAG,GATGGAACG,GATGGTACG,GGTGGAACG
gene10	CCAAATCAC	49	5	CCAAATCAC,CCAAATCAG,CCAAATCCC,CCTAATCAC,CTAAATCAC
gene11	TTCATACGA	72	3	TTCATACGA,TTCATACGC,TTCGTACGA
gene11	ACATATGCG	62	5	ACACATGCG,ACATACGCG,ACATATGCG,ACATTTGCG,CCATATGCG
gene11	ACTTAGAGC	46	4	ACATAGAGC,ACTTAGAGC,ACTTAGAGG,ACTTGGAGC
gene11	ACTTACAGC	14	1	ACTTACAGC
gene12	GGTACGCAC	65	5	GGGACGCAC,GGTACGAAC,GGTACGCAC,GGTACGCAG,GGTACGGAC
gene12	AAGAGAATA	65	5	AACAGAATA,AAGAGAATA,AAGAGCATA,AAGATAATA,TAGAGAATA
gene12	ACGACACGG	48	5	ACCACACGG,ACGACACGG,ACGACACTG,ACGACGCGG,TCGACACGG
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
