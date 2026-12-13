#!/usr/bin/env python3
"""Grader for gc-window-skew-a.

The expected answer is embedded here rather than mounted from ../gold: Harbor
uploads tests/ only at verification time, so nothing in this file is visible to
the agent while it works.
"""
from __future__ import annotations

import sys
from pathlib import Path

OUT = Path("/app/output/result.tsv")

EXPECTED = """\
seq_id	start_1based	end_1based	gc_fraction	gc_skew
ctg2	73	113	0.487805	0.100000
ctg2	79	119	0.487805	-0.200000
ctg2	235	275	0.512195	-0.142857
ctg2	241	281	0.487805	0.100000
ctg2	247	287	0.560976	-0.043478
ctg2	253	293	0.536585	-0.181818
ctg2	259	299	0.512195	-0.238095
ctg3	1	41	0.658537	-0.333333
ctg3	7	47	0.658537	-0.407407
ctg3	13	53	0.609756	-0.200000
ctg3	19	59	0.634146	-0.153846
ctg3	25	65	0.634146	0.000000
ctg3	31	71	0.658537	0.185185
ctg3	37	77	0.682927	0.214286
ctg3	43	83	0.658537	0.185185
ctg3	49	89	0.658537	0.111111
ctg3	55	95	0.731707	-0.066667
ctg3	61	101	0.731707	-0.066667
ctg3	67	107	0.707317	-0.103448
ctg3	73	113	0.707317	-0.172414
ctg3	79	119	0.756098	-0.225806
ctg3	85	125	0.756098	-0.161290
ctg3	91	131	0.804878	0.090909
ctg3	97	137	0.756098	0.096774
ctg3	103	143	0.731707	0.066667
ctg3	109	149	0.756098	0.096774
ctg3	115	155	0.682927	0.214286
ctg3	121	161	0.682927	0.285714
ctg3	127	167	0.707317	0.172414
ctg3	133	173	0.682927	0.000000
ctg3	139	179	0.731707	0.000000
ctg3	145	185	0.731707	0.066667
ctg3	151	191	0.804878	-0.030303
ctg3	157	197	0.829268	-0.058824
ctg3	163	203	0.804878	-0.151515
ctg3	169	209	0.804878	-0.212121
ctg3	175	215	0.804878	-0.090909
ctg3	181	221	0.780488	-0.125000
ctg3	187	227	0.804878	-0.212121
ctg3	193	233	0.756098	-0.096774
ctg3	199	239	0.756098	-0.032258
ctg3	205	245	0.707317	-0.034483
ctg3	211	251	0.682927	-0.214286
ctg3	217	257	0.682927	-0.214286
ctg3	223	263	0.682927	-0.142857
ctg3	229	269	0.707317	-0.172414
ctg3	235	275	0.731707	-0.200000
ctg3	241	281	0.756098	-0.096774
ctg3	247	287	0.804878	-0.090909
ctg3	253	293	0.756098	0.096774
ctg3	259	299	0.682927	-0.071429
ctg5	31	71	0.512195	-0.714286
ctg5	37	77	0.585366	-0.583333
ctg5	43	83	0.560976	-0.565217
ctg5	49	89	0.536585	-0.454545
ctg5	55	95	0.512195	-0.238095
ctg5	61	101	0.512195	-0.142857
ctg5	67	107	0.512195	0.047619
ctg5	211	251	0.512195	0.047619
ctg5	217	257	0.560976	0.130435
ctg5	223	263	0.560976	-0.043478
ctg5	229	269	0.585366	-0.083333
ctg5	235	275	0.560976	0.130435
ctg5	241	281	0.512195	0.142857
ctg5	247	287	0.560976	-0.217391
ctg5	253	293	0.512195	-0.238095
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
