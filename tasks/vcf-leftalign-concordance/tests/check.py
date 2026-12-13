#!/usr/bin/env python3
"""Grader for vcf-leftalign-concordance.

The expected answer is embedded here rather than mounted from ../gold: Harbor
uploads tests/ only at verification time, so nothing in this file is visible to
the agent while it works.
"""
from __future__ import annotations

import sys
from pathlib import Path

OUT = Path("/app/output/concordance.tsv")

EXPECTED = """\
pos	ref	alt	status
570	T	G	shared
2549	G	GACGAA	shared
2939	A	C	shared
4194	A	T	shared
4601	C	CTTGT	shared
4914	T	TA	only_a
5101	CG	C	shared
5282	A	ACTGG	shared
5347	G	C	shared
5688	CAGCA	C	shared
6114	T	TGA	shared
6353	T	G	shared
6846	TC	T	only_a
7301	G	GC	only_a
7545	AGATAT	A	only_a
7982	T	A	only_b
8019	T	A	shared
8154	T	TAAG	shared
8252	TACA	T	only_b
8316	CAATA	C	shared
8336	C	CATCTG	shared
8552	T	G	shared
8590	G	T	only_b
8812	C	CTTGAG	only_b
9074	A	G	shared
9096	T	C	shared
9702	A	AGTTAC	shared
9833	G	GT	only_b
9976	A	ATGTCG	shared
10023	G	GCTGGT	shared
10094	A	T	only_b
10840	T	TA	shared
10875	C	G	only_a
10934	TGTGC	T	shared
11205	C	A	only_a
11270	G	C	only_a
11354	TCCTTC	T	shared
11378	CGA	C	only_a
12545	T	TA	shared
13025	T	TAAAG	shared
13304	C	CGA	only_b
13447	T	TA	only_a
14964	A	G	only_b
15158	C	CG	only_b
15244	T	C	shared
15269	A	AT	only_a
15390	TA	T	shared
15458	GGT	G	shared
15556	AGG	A	shared
15620	TC	T	only_b
15796	GA	G	only_b
15923	T	TCG	only_b
16530	C	A	shared
16691	T	TTGG	shared
17264	ATCGTT	A	shared
18067	T	C	shared
18200	T	G	shared
18288	AT	A	shared
18633	AACAC	A	only_b
18642	A	ATC	only_a
18746	G	GTCTTC	only_b
19139	C	G	shared
19377	T	TTTAA	shared
20475	TTC	T	shared
20673	T	A	shared
20715	C	A	only_b
21004	T	TCCTA	shared
21111	T	TAC	only_b
21276	C	G	only_a
21281	GTAGA	G	only_b
21575	CGT	C	only_b
22483	A	C	shared
22724	G	T	only_a
22979	C	T	shared
23001	GAA	G	shared
23068	A	AGGGT	shared
23542	T	TG	shared
23974	C	G	shared
24001	T	G	only_a
24186	A	T	shared
24414	G	T	shared
24447	G	GCT	only_a
24806	CCA	C	only_b
25007	G	C	only_a
25121	TC	T	only_b
25428	G	GTATGA	only_a
25873	T	TTGGG	only_b
25935	T	TCG	shared
26441	G	GGCA	shared
26595	A	ACAC	only_a
26727	CG	C	only_b
26738	T	G	only_b
27120	T	G	only_a
27400	G	GCTTT	shared
28502	GTCGTT	G	shared
28784	G	T	only_a
29000	C	CTGCCT	shared
29141	GAC	G	only_a
29491	C	G	only_a
29526	G	T	only_a
29664	A	G	shared
29944	AGCC	A	only_a
30635	TTCACC	T	shared
30688	CT	C	shared
30977	A	T	shared
31060	T	TCGTC	shared
31083	T	TGCTAA	shared
31155	C	A	shared
31224	TGACA	T	only_a
31368	AAC	A	only_b
31591	C	CT	shared
31893	GGCAAC	G	shared
32013	C	CT	only_a
32475	C	G	shared
32554	G	T	shared
32709	A	ATTG	shared
33008	C	G	only_a
34058	T	TGAA	shared
34082	C	CTAT	shared
34143	T	G	only_b
34228	T	C	shared
34416	G	GGAC	shared
35259	A	AAAT	only_a
35594	ATTTTT	A	shared
36215	G	GCA	only_a
36623	T	TAAC	shared
37096	A	AGT	shared
37349	C	CAG	shared
37572	A	C	only_a
37586	T	G	only_a
37927	CT	C	shared
37954	T	TGAAG	shared
38297	T	G	only_a
38345	A	AC	only_a
38409	A	T	only_a
38752	GCTCA	G	shared
38854	C	CTCT	only_b
39247	A	T	shared
39590	TGA	T	shared
40192	G	A	shared
40793	T	C	shared
40976	G	A	only_b
41558	A	G	shared
41589	G	T	only_b
41624	A	T	only_a
41759	A	ATAT	only_b
43205	CTGGCT	C	shared
43323	T	G	only_b
43711	A	G	shared
44408	GATT	G	shared
45334	CTT	C	shared
45441	C	CCGG	only_b
46082	A	G	only_a
46084	A	T	only_a
46899	A	AC	shared
46909	GTTT	G	shared
47122	CTCT	C	shared
47228	A	AACAGT	shared
47244	C	A	only_b
47581	A	AGGG	only_a
47594	TTC	T	shared
47863	CA	C	shared
48336	TCA	T	shared
48391	G	GATA	shared
48528	GAAAA	G	shared
48707	TAAGA	T	shared
48888	T	TGGG	shared
49208	GAGGT	G	only_b
49445	A	G	shared
50230	T	TACGCA	only_b
50407	C	T	shared
51227	C	A	shared
51346	GGAAGA	G	shared
51756	TA	T	only_b
52098	T	A	shared
52235	A	G	shared
52449	T	TCTC	only_b
52541	C	T	only_b
52664	CGATG	C	shared
53032	C	CTT	shared
53706	C	G	only_b
53736	T	A	shared
53885	A	T	shared
54017	T	TTGA	shared
55159	A	G	shared
55393	C	T	shared
55962	G	T	shared
56291	TGA	T	only_b
56404	A	T	shared
56942	A	T	only_b
56952	A	AATG	shared
57132	CA	C	shared
57286	T	C	shared
57561	TCTGA	T	only_a
58028	T	G	shared
58693	A	T	only_a
58707	A	T	shared
58845	AGT	A	shared
58858	G	C	shared
58934	C	CTATTT	shared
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
            if abs(gf - wf) > 1e-06:
                fail(f"line {i} column {col}: actual={gv} gold={wv}")
    print("ok")


main()
