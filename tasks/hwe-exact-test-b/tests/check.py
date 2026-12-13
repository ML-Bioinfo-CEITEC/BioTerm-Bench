#!/usr/bin/env python3
"""Grader for hwe-exact-test-b.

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
v001	19	13	18	49	0.00067958	1
v002	31	9	10	29	0.00012196	1
v003	49	0	1	2	0.01010101	1
v004	41	3	6	15	0.00000668	1
v005	24	10	16	42	0.00002875	1
v006	28	8	14	36	0.00000379	1
v007	14	18	18	46	0.05147905	0
v008	9	19	22	37	0.22514344	0
v009	13	22	15	48	0.40496775	0
v010	30	10	10	30	0.00032434	1
v011	27	10	13	36	0.00010041	1
v012	18	12	20	48	0.00022164	1
v013	40	1	9	19	0.00000000	1
v014	11	14	25	36	0.00613493	1
v015	12	12	26	36	0.00078132	1
v016	24	19	7	33	0.34204013	0
v017	15	13	22	43	0.00119208	1
v018	33	2	15	32	0.00000000	1
v019	26	11	13	37	0.00020974	1
v020	14	15	21	43	0.00845075	1
v021	29	9	12	33	0.00003601	1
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
