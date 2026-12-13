#!/usr/bin/env python3
"""Grader for kmer-index-similar-pairs.

The expected answer is embedded here rather than mounted from ../gold: Harbor
uploads tests/ only at verification time, so nothing in this file is visible to
the agent while it works.
"""
from __future__ import annotations

import sys
from pathlib import Path

OUT = Path("/app/output/similar_pairs.tsv")

EXPECTED = """\
seq_a	seq_b	n_shared_kmers
seq10543	seq19000	130
seq05546	seq06413	121
seq07273	seq19865	121
seq08309	seq12417	121
seq09645	seq18070	118
seq01397	seq02220	113
seq09894	seq15638	113
seq07168	seq17010	111
seq00075	seq14064	106
seq02754	seq08206	106
seq00996	seq18581	97
seq09239	seq16795	95
seq09549	seq15552	92
seq02265	seq17853	91
seq07260	seq18678	91
seq03284	seq04504	90
seq11049	seq15685	90
seq13165	seq19540	85
seq05292	seq10157	82
seq08277	seq10615	81
seq07076	seq19624	79
seq10266	seq13948	78
seq02732	seq16104	76
seq07603	seq07775	76
seq11056	seq16601	75
seq05358	seq14166	74
seq06870	seq15916	74
seq16336	seq17708	74
seq00730	seq10640	73
seq00969	seq05882	73
seq10121	seq17574	73
seq01220	seq02799	72
seq12694	seq15748	72
seq06293	seq13828	69
seq15428	seq19345	69
seq02300	seq07655	67
seq00160	seq06935	66
seq02421	seq15018	66
seq12149	seq12604	65
seq01053	seq17893	64
seq01661	seq05507	64
seq11551	seq12811	63
seq04644	seq14692	61
seq03007	seq11929	60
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
