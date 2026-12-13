#!/usr/bin/env python3
"""Grader for hwe-exact-test-a.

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
v001	10	15	15	35	0.19525711	0
v002	17	13	10	33	0.04870535	1
v003	29	2	9	20	0.00000014	1
v004	27	6	7	20	0.00038647	1
v005	19	6	15	36	0.00001200	1
v006	33	1	6	13	0.00000083	1
v007	14	6	20	34	0.00000945	1
v008	11	8	21	30	0.00040450	1
v009	29	4	7	18	0.00003479	1
v010	35	0	5	10	0.00000040	1
v011	16	12	12	36	0.01283212	1
v012	31	6	3	12	0.02585556	1
v013	23	4	13	30	0.00000038	1
v014	13	17	10	37	0.35497578	0
v015	7	17	16	31	0.51523363	0
v016	27	3	10	23	0.00000041	1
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
