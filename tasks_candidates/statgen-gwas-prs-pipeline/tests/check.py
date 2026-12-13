#!/usr/bin/env python3
"""Grader for statgen-gwas-prs-pipeline. The answer key is embedded below (never visible to the agent)."""
import csv, json, math, os, sys
OUT = os.environ.get("BT_OUT", "/app/output")
SPEC = json.loads('[{"type": "rows", "file": "clumped.tsv", "id_col": "variant_id", "exact_ids": true, "cols": {"beta": {"rtol": 0.0001, "atol": 1e-07}, "p": {"kind": "log10p", "atol": 0.01}}, "expected": {"rs81244000451": {"beta": -0.3776013412018313, "p": 8.059865138461865e-13}, "rs19676831671": {"beta": -0.35127490089482044, "p": 2.591796454379172e-09}, "rs40283461178": {"beta": -0.26175405197269086, "p": 1.85166828915365e-07}, "rs25080750539": {"beta": -0.3246505022169002, "p": 2.832928452715147e-06}, "rs20904151450": {"beta": -0.29523456452701563, "p": 7.024358659561014e-06}}}, {"type": "json", "file": "r2.json", "fields": {"n_variants": [5, {"kind": "int"}], "r2_base": [0.06596190785561484, {"rtol": 1e-05, "atol": 1e-06}], "r2_full": [0.13177191551298195, {"rtol": 1e-05, "atol": 1e-06}], "delta_r2": [0.06581000765736711, {"rtol": 0.0001, "atol": 1e-06}]}}]')


def fail(msg):
    print("FAIL: " + msg, file=sys.stderr)
    sys.exit(1)


def path(f):
    p = os.path.join(OUT, f)
    if not os.path.exists(p):
        fail(f"missing output {f}")
    return p


def lines(f):
    return [l.strip() for l in open(path(f)) if l.strip()]


def table(f):
    rows = list(csv.DictReader(open(path(f)), delimiter="\t"))
    if not rows:
        fail(f"{f}: no rows")
    return rows


def num(x, where):
    try:
        v = float(x)
    except (TypeError, ValueError):
        fail(f"{where}: {x!r} is not a number")
    if math.isnan(v):
        fail(f"{where}: NaN")
    return v


def close(got, exp, rtol, atol):
    return abs(got - exp) <= max(atol, rtol * abs(exp))


def check_set(c):
    got = set(lines(c["file"])) if not c.get("column") else {r[c["column"]].strip() for r in table(c["file"])}
    exp = set(c["expected"])
    if got != exp:
        fail(f"{c['file']}: {len(got - exp)} unexpected, {len(exp - got)} missing "
             f"(e.g. extra {sorted(got - exp)[:3]}, missing {sorted(exp - got)[:3]})")


def check_pcs(c):
    rows = table(c["file"])
    idc = c["id_col"]
    for col in [idc] + c["pc_cols"]:
        if col not in rows[0]:
            fail(f"{c['file']}: column {col} missing")
    got = {r[idc].strip(): r for r in rows}
    if set(got) != set(c["expected"]):
        fail(f"{c['file']}: sample set differs ({len(set(got) ^ set(c['expected']))} mismatches)")
    ids = sorted(c["expected"])
    for k, col in enumerate(c["pc_cols"]):
        a = [num(got[i][col], f"{c['file']}:{i}:{col}") for i in ids]
        b = [c["expected"][i][k] for i in ids]
        ma, mb = sum(a) / len(a), sum(b) / len(b)
        sab = sum((x - ma) * (y - mb) for x, y in zip(a, b))
        saa = sum((x - ma) ** 2 for x in a)
        sbb = sum((y - mb) ** 2 for y in b)
        r = sab / math.sqrt(saa * sbb) if saa > 0 and sbb > 0 else 0.0
        if abs(r) < c["min_abs_corr"]:
            fail(f"{c['file']}: {col} |corr| with reference = {abs(r):.4f} < {c['min_abs_corr']}")


def check_labels(c):
    rows = table(c["file"])
    got = {r[c["id_col"]].strip(): r[c["label_col"]].strip() for r in rows}
    if set(got) != set(c["expected"]):
        fail(f"{c['file']}: sample set differs")
    agree = sum(got[k] == v for k, v in c["expected"].items()) / len(c["expected"])
    if agree < c["min_agreement"]:
        fail(f"{c['file']}: label agreement {agree:.3f} < {c['min_agreement']}")


def check_rows(c):
    rows = table(c["file"])
    idc = c["id_col"]
    got = {}
    for r in rows:
        if idc not in r:
            fail(f"{c['file']}: column {idc} missing")
        got[r[idc].strip()] = r
    if c.get("exact_ids") and set(got) != set(c["expected"]):
        fail(f"{c['file']}: id set differs ({len(set(got) - set(c['expected']))} extra, "
             f"{len(set(c['expected']) - set(got))} missing)")
    for key, exp in c["expected"].items():
        if key not in got:
            fail(f"{c['file']}: row {key} missing")
        for col, rule in c["cols"].items():
            if col not in got[key]:
                fail(f"{c['file']}: column {col} missing")
            v = got[key][col].strip()
            check_value(f"{c['file']}:{key}:{col}", v, exp[col], rule)


def check_value(where, v, exp, rule):
    kind = rule.get("kind", "num")
    if kind == "str":
        if v.upper() != str(exp).upper():
            fail(f"{where}: got {v!r}, expected {exp!r}")
    elif kind == "int":
        if int(round(num(v, where))) != int(exp):
            fail(f"{where}: got {v}, expected {exp}")
    elif kind == "log10p":
        g = num(v, where)
        if g <= 0:
            fail(f"{where}: p-value {v} not positive")
        if abs(-math.log10(g) - (-math.log10(exp))) > max(rule.get("atol", 0.01), 1e-3 * -math.log10(exp)):
            fail(f"{where}: p={v}, expected {exp:.6g}")
    else:
        if not close(num(v, where), exp, rule.get("rtol", 1e-4), rule.get("atol", 1e-6)):
            fail(f"{where}: got {v}, expected {exp:.10g}")


def check_json(c):
    try:
        d = json.load(open(path(c["file"])))
    except ValueError as e:
        fail(f"{c['file']}: not valid JSON ({e})")
    for k, (exp, rule) in c["fields"].items():
        if k not in d:
            fail(f"{c['file']}: key {k} missing")
        check_value(f"{c['file']}:{k}", str(d[k]), exp, rule)


for c in SPEC:
    {"set": check_set, "pcs": check_pcs, "labels": check_labels, "rows": check_rows, "json": check_json}[c["type"]](c)
print("PASS")
