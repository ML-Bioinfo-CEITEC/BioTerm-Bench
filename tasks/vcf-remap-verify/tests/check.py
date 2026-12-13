#!/usr/bin/env python3
"""Grader for vcf-remap-verify.

The expected answer is embedded here rather than mounted from ../gold: Harbor
uploads tests/ only at verification time, so nothing in this file is visible to
the agent while it works.
"""
from __future__ import annotations

import sys
from pathlib import Path

OUT = Path("/app/output/remapped.tsv")

EXPECTED = """\
old_chrom	old_pos	new_chrom	new_pos	new_ref	new_alt	status
old1	510	new1	1010	G	A	ref_mismatch
old1	525	new1	1025	G	T	ref_mismatch
old1	571	new1	1071	A	G	mapped
old1	657	new1	1157	A	T	ref_mismatch
old1	687	new1	1187	C	C	ref_mismatch
old1	1161	new1	1661	T	C	mapped
old1	1313	.	.	.	.	unmapped
old1	1544	.	.	.	.	unmapped
old1	1700	.	.	.	.	unmapped
old1	1737	.	.	.	.	unmapped
old1	2076	new1	3725	G	C	ref_mismatch
old1	2331	new1	3470	A	A	ref_mismatch
old1	2402	new1	3399	A	G	mapped
old1	2407	new1	3394	C	T	mapped
old1	2571	new1	3230	T	G	mapped
old1	2883	.	.	.	.	unmapped
old1	3072	.	.	.	.	unmapped
old2	111	new2	890	T	A	mapped
old2	393	new2	608	C	A	mapped
old2	456	new2	545	T	G	mapped
old2	648	new2	353	A	G	mapped
old2	835	new2	166	A	G	ref_mismatch
old2	1035	.	.	.	.	unmapped
old2	1120	.	.	.	.	unmapped
old2	1229	.	.	.	.	unmapped
old2	2203	new2	2703	C	A	mapped
old2	2205	new2	2705	A	G	mapped
old2	2412	.	.	.	.	unmapped
old2	2422	.	.	.	.	unmapped
old2	2595	.	.	.	.	unmapped
old2	2596	.	.	.	.	unmapped
old2	2657	.	.	.	.	unmapped
old2	3085	.	.	.	.	unmapped
old2	3089	.	.	.	.	unmapped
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
