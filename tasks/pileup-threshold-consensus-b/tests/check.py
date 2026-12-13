#!/usr/bin/env python3
"""Grader for pileup-threshold-consensus-b.

The expected answer is embedded here rather than mounted from ../gold: Harbor
uploads tests/ only at verification time, so nothing in this file is visible to
the agent while it works.
"""
from __future__ import annotations

import sys
from pathlib import Path

OUT = Path("/app/output/result.tsv")

EXPECTED = """\
contig	position	reference	depth	consensus	top_fraction	differs_from_reference
chr1	7	C	44	N	0.431818	0
chr1	14	G	32	N	0.406250	0
chr1	21	G	41	N	0.341463	0
chr1	28	G	50	N	0.380000	0
chr1	35	C	36	G	0.472222	1
chr1	42	C	31	N	0.387097	0
chr1	49	T	46	N	0.413043	0
chr1	56	C	28	N	0.357143	0
chr1	63	A	23	C	0.782609	1
chr1	70	C	41	N	0.390244	0
chr1	77	A	51	N	0.372549	0
chr1	84	C	22	G	0.500000	1
chr1	91	C	30	T	0.533333	1
chr1	98	G	16	A	0.500000	1
chr1	105	A	30	N	0.333333	0
chr1	112	C	23	A	0.652174	1
chr1	119	T	46	N	0.369565	0
chr1	126	G	41	A	0.463415	1
chr1	133	T	41	N	0.439024	0
chr1	140	T	25	N	0.400000	0
chr1	147	A	54	N	0.333333	0
chr1	154	T	43	N	0.395349	0
chr1	161	C	5	N	0.600000	0
chr1	168	T	32	G	0.593750	1
chr1	175	A	23	T	0.695652	1
chr1	182	A	20	G	0.550000	1
chr1	189	A	44	N	0.409091	0
chr1	196	C	54	N	0.333333	0
chr1	203	G	21	N	0.428571	0
chr1	210	C	53	N	0.283019	0
chr1	217	G	16	N	0.375000	0
chr1	224	C	29	A	0.482759	1
chr1	231	G	37	N	0.351351	0
chr1	238	A	38	N	0.394737	0
chr1	245	C	32	N	0.437500	0
chr1	252	G	41	N	0.341463	0
chr1	259	A	19	A	0.473684	0
chr1	266	G	46	N	0.391304	0
chr1	273	T	48	N	0.395833	0
chr1	280	A	40	N	0.400000	0
chr1	287	A	36	G	0.500000	1
chr1	294	G	40	N	0.350000	0
chr1	301	G	21	N	0.333333	0
chr1	308	G	39	N	0.358974	0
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
