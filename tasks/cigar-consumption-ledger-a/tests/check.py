#!/usr/bin/env python3
"""Grader for cigar-consumption-ledger-a.

The expected answer is embedded here rather than mounted from ../gold: Harbor
uploads tests/ only at verification time, so nothing in this file is visible to
the agent while it works.
"""
from __future__ import annotations

import sys
from pathlib import Path

OUT = Path("/app/output/result.tsv")

EXPECTED = """\
read_id	cigar	reference_span	query_consumed	aligned_bases	inserted_bases	deleted_bases	skipped_bases	clipped_bases
read001	8M16S5H2=	10	26	10	0	0	0	21
read002	10M23H7P11S	10	21	10	0	0	0	34
read003	3M15D16I21H	18	19	3	16	15	0	21
read004	10M22S4N14D	28	32	10	0	14	4	22
read005	3M11I1H10S	3	24	3	11	0	0	11
read006	13M5=14D22=	54	40	40	0	14	0	0
read007	21M23D19D17H	63	21	21	0	42	0	17
read008	6M1I15=11H	21	22	21	1	0	0	11
read009	14M13D15=21S	42	50	29	0	13	0	21
read010	7M2I7X18S	14	34	14	2	0	0	18
read011	15M2=12S11X	28	40	28	0	0	0	12
read012	3M19M7M10S	29	39	29	0	0	0	10
read013	18M4M10P8N	30	22	22	0	0	8	0
read014	8M6N18P4D	18	8	8	0	4	6	0
read015	6M16I1I18M	24	41	24	17	0	0	0
read016	16M4N19N23P	39	16	16	0	0	23	0
read017	9M18H17M22M	48	48	48	0	0	0	18
read018	21M7X14=11=	53	53	53	0	0	0	0
read019	24M13H3N9I	27	33	24	9	0	3	13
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
