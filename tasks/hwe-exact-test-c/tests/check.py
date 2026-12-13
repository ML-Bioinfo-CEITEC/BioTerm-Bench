#!/usr/bin/env python3
"""Grader for hwe-exact-test-c.

The expected answer is embedded here rather than mounted from ../gold: Harbor
uploads tests/ only at verification time, so nothing in this file is visible to
the agent while it works.
"""
from __future__ import annotations

import sys
from pathlib import Path

OUT = Path("/app/output/result.tsv")

EXPECTED = """\
variant	hom_ref	heterozygous	hom_alt	minor_allele_count	exact_p	fails_hwe
v001	40	9	11	31	0.00000759	1
v002	18	25	17	59	0.20288788	0
v003	56	0	4	8	0.00000058	1
v004	37	5	18	41	0.00000000	1
v005	18	21	21	57	0.02136730	1
v006	12	12	36	36	0.00007886	1
v007	52	4	4	12	0.00027489	1
v008	40	9	11	31	0.00000759	1
v009	25	16	19	54	0.00053255	1
v010	33	13	14	41	0.00009001	1
v011	39	12	9	30	0.00061542	1
v012	30	11	19	49	0.00000182	1
v013	15	26	19	56	0.31001642	0
v014	43	5	12	29	0.00000001	1
v015	45	1	14	29	0.00000000	1
v016	19	21	20	59	0.02120874	1
v017	22	19	19	57	0.00474329	1
v018	29	10	21	52	0.00000019	1
v019	24	16	20	56	0.00029743	1
v020	31	12	17	46	0.00000734	1
v021	28	12	20	52	0.00000383	1
v022	32	10	18	46	0.00000073	1
v023	22	19	19	57	0.00474329	1
v024	51	2	7	16	0.00000007	1
v025	22	10	28	54	0.00000021	1
v026	22	21	17	55	0.02179978	1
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
