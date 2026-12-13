#!/usr/bin/env python3
"""Grader for pileup-threshold-consensus-c.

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
chr1	7	C	33	N	0.393939	0
chr1	14	A	50	N	0.440000	0
chr1	21	A	32	N	0.437500	0
chr1	28	C	54	N	0.370370	0
chr1	35	T	45	C	0.533333	1
chr1	42	T	28	A	0.821429	1
chr1	49	A	57	N	0.315789	0
chr1	56	A	62	N	0.387097	0
chr1	63	G	50	N	0.400000	0
chr1	70	T	59	N	0.406780	0
chr1	77	T	65	N	0.323077	0
chr1	84	C	43	N	0.325581	0
chr1	91	A	46	N	0.434783	0
chr1	98	T	29	N	0.379310	0
chr1	105	T	52	N	0.461538	0
chr1	112	C	43	N	0.441860	0
chr1	119	A	46	N	0.369565	0
chr1	126	A	45	N	0.422222	0
chr1	133	C	28	T	0.714286	1
chr1	140	A	34	N	0.352941	0
chr1	147	A	40	A	0.575000	0
chr1	154	T	44	N	0.431818	0
chr1	161	C	11	N	0.363636	0
chr1	168	C	50	N	0.400000	0
chr1	175	G	44	A	0.500000	1
chr1	182	T	43	N	0.488372	0
chr1	189	C	82	N	0.292683	0
chr1	196	T	46	N	0.369565	0
chr1	203	G	61	N	0.393443	0
chr1	210	C	39	A	0.538462	1
chr1	217	T	44	N	0.409091	0
chr1	224	T	41	N	0.487805	0
chr1	231	C	53	N	0.452830	0
chr1	238	G	44	N	0.295455	0
chr1	245	T	56	N	0.357143	0
chr1	252	C	54	N	0.425926	0
chr1	259	T	43	N	0.441860	0
chr1	266	T	60	N	0.366667	0
chr1	273	C	62	N	0.338710	0
chr1	280	G	66	N	0.348485	0
chr1	287	A	84	N	0.285714	0
chr1	294	C	50	N	0.460000	0
chr1	301	C	43	N	0.348837	0
chr1	308	A	76	N	0.315789	0
chr1	315	C	66	N	0.363636	0
chr1	322	C	38	N	0.421053	0
chr1	329	G	82	N	0.292683	0
chr1	336	A	47	N	0.361702	0
chr1	343	G	34	G	0.617647	0
chr1	350	T	75	N	0.280000	0
chr1	357	T	43	C	0.534884	1
chr1	364	G	64	N	0.343750	0
chr1	371	C	46	N	0.326087	0
chr1	378	C	49	N	0.448980	0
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
