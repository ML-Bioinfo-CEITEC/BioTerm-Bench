#!/usr/bin/env python3
"""Grader for cigar-consumption-ledger-b.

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
read001	17M15P23S3H15M	32	55	32	0	0	0	26
read002	22M24I15X23H11I	37	72	37	35	0	0	23
read003	7M12D2I12P21N	40	9	7	2	12	21	0
read004	18M9S18X13H18I	36	63	36	18	0	0	22
read005	10M1=21M23X18N	73	55	55	0	0	18	0
read006	5M13I17P6M7X	18	31	18	13	0	0	0
read007	15M4H2S7P6D	21	17	15	0	6	0	6
read008	10M13H17N17D16X	60	26	26	0	17	17	13
read009	2M6P14I11M8I	13	35	13	22	0	0	0
read010	7M19S1M19S8D	16	46	8	0	8	0	38
read011	5M5X7X8X22D	47	25	25	0	22	0	0
read012	6M6D21D8=1X	42	15	15	0	27	0	0
read013	3M15D11X2X4M	35	20	20	0	15	0	0
read014	14M1=5H3I20M	35	38	35	3	0	0	5
read015	19M20I4H4I3S	19	46	19	24	0	0	7
read016	21M5I12I15I16S	21	69	21	32	0	0	16
read017	12M20X15P1P23M	55	55	55	0	0	0	0
read018	11M8I21M21I12S	32	73	32	29	0	0	12
read019	3M18=19=17D19X	76	59	59	0	17	0	0
read020	3M16X12N11I5M	36	35	24	11	0	12	0
read021	7M1M10P5S19I	8	32	8	19	0	0	5
read022	22M2M4M19M5M	52	52	52	0	0	0	0
read023	14M21N24=17P1M	60	39	39	0	0	21	0
read024	16M23I10N9=9N	44	48	25	23	0	19	0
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
