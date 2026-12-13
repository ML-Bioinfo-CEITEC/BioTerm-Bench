#!/usr/bin/env python3
"""Grader for cigar-consumption-ledger-d.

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
read001	22M9N19S8D22H4M4D	47	45	26	0	12	9	41
read002	16M6D13M23P8=2=13=	58	52	52	0	6	0	0
read003	24M4H22P11=1I15P1H	35	36	35	1	0	0	5
read004	16M2M22P10H13H3S13I	18	34	18	13	0	0	26
read005	7M20=5M5P17P16N11D	59	32	32	0	11	16	0
read006	8M12P6M12I24P7P5X	19	31	19	12	0	0	0
read007	19M16S5D4N22=9S10H	50	66	41	0	5	4	35
read008	24M4X20D24I1=16N5P	65	53	29	24	20	16	0
read009	23M12D2M23=7D22X1H	89	70	70	0	19	0	1
read010	1M5M16I3N2H10N21P	19	22	6	16	0	13	2
read011	18M21S13D1M19N9N15D	75	40	19	0	28	28	21
read012	23M14N2=14I8P3D20H	42	39	25	14	3	14	20
read013	24M1D22N6P16N17M19D	99	41	41	0	20	38	0
read014	15M1I19H10S5X13=5P	33	44	33	1	0	0	29
read015	16M1P5S10H9D9P7M	32	28	23	0	9	0	15
read016	8M6X8I4P17D9M24X	64	55	47	8	17	0	0
read017	12M12I13P22S22S22H13H	12	68	12	12	0	0	79
read018	5M18=7H11X1=15M15H	50	50	50	0	0	0	22
read019	12M4D13X19=2=14D19S	64	65	46	0	18	0	19
read020	8M20H10X7I19S4=23N	45	48	22	7	0	23	39
read021	22M18=5P15=2N18X3=	78	76	76	0	0	2	0
read022	3M23=9S22H5I22P3N	29	40	26	5	0	3	31
read023	2M5S18M23H11X9N18N	58	36	31	0	0	27	28
read024	2M17H19D11M15=9N18H	56	28	28	0	19	9	35
read025	2M17D14=5I8X13H13H	41	29	24	5	17	0	26
read026	18M19X14I1I4=17N9M	67	65	50	15	0	17	0
read027	6M4X23=20H18X23M7D	81	74	74	0	7	0	20
read028	10M3X16=16N3N8D1=	57	30	30	0	8	19	0
read029	14M12H6N20S10S14=11N	45	58	28	0	0	17	42
read030	21M18D1X18X12=11D2S	81	54	52	0	29	0	2
read031	14M12P3S16S12=12I13N	39	57	26	12	0	13	19
read032	10M24N2P10X1H23X13N	80	43	43	0	0	37	1
read033	12M17X16P12D3N15P12=	56	41	41	0	12	3	0
read034	12M6I10N6N21I18I17S	28	74	12	45	0	16	17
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
