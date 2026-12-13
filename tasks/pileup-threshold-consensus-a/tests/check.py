#!/usr/bin/env python3
"""Grader for pileup-threshold-consensus-a.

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
chr1	7	A	34	N	0.382353	0
chr1	14	A	20	T	0.650000	1
chr1	21	T	25	A	0.480000	1
chr1	28	G	17	T	0.647059	1
chr1	35	C	44	N	0.295455	0
chr1	42	G	22	G	0.409091	0
chr1	49	C	37	N	0.324324	0
chr1	56	C	33	N	0.363636	0
chr1	63	T	33	N	0.363636	0
chr1	70	A	41	N	0.317073	0
chr1	77	T	34	N	0.382353	0
chr1	84	G	28	G	0.500000	0
chr1	91	C	39	N	0.333333	0
chr1	98	C	18	A	0.777778	1
chr1	105	G	32	C	0.437500	1
chr1	112	T	32	T	0.437500	0
chr1	119	A	29	N	0.379310	0
chr1	126	G	34	N	0.382353	0
chr1	133	A	33	N	0.363636	0
chr1	140	A	31	N	0.322581	0
chr1	147	T	27	C	0.481481	1
chr1	154	T	25	A	0.400000	1
chr1	161	G	11	G	0.545455	0
chr1	168	G	33	N	0.333333	0
chr1	175	A	28	N	0.357143	0
chr1	182	G	39	N	0.333333	0
chr1	189	G	30	N	0.333333	0
chr1	196	A	8	N	0.625000	0
chr1	203	A	39	N	0.358974	0
chr1	210	T	28	N	0.392857	0
chr1	217	A	30	C	0.466667	1
chr1	224	C	31	C	0.451613	0
chr1	231	A	36	N	0.388889	0
chr1	238	A	34	T	0.411765	1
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
