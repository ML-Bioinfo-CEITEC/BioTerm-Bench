#!/usr/bin/env python3
"""Grader for statgen-gwas-a. The answer key is embedded below (never visible to the agent)."""
import csv, json, math, os, sys
OUT = os.environ.get("BT_OUT", "/app/output")
SPEC = json.loads('[{"type": "json", "file": "lead.json", "fields": {"variant_id": ["rs29731621290", {"kind": "str"}], "effect_allele": ["G", {"kind": "str"}], "n": [792, {"kind": "int"}], "beta": [0.31508070221471396, {"rtol": 0.0001, "atol": 1e-07}], "se": [0.054002227161225186, {"rtol": 0.0001, "atol": 1e-07}], "p": [7.886602883421724e-09, {"kind": "log10p", "atol": 0.01}]}}, {"type": "rows", "file": "gwas.tsv", "id_col": "variant_id", "cols": {"effect_allele": {"kind": "str"}, "n": {"kind": "int"}, "beta": {"rtol": 0.0001, "atol": 1e-07}, "se": {"rtol": 0.0001, "atol": 1e-07}, "p": {"kind": "log10p", "atol": 0.01}}, "expected": {"rs81501290002": {"effect_allele": "G", "n": 789, "beta": 0.11834987742488864, "se": 0.06971355804945616, "p": 0.08997043619856009}, "rs73006680095": {"effect_allele": "G", "n": 795, "beta": -0.05425125644090334, "se": 0.14997104175358583, "p": 0.7176397870389419}, "rs1093340242": {"effect_allele": "A", "n": 793, "beta": -0.3435850170890559, "se": 0.13630712378988388, "p": 0.01191035410172527}, "rs61012620301": {"effect_allele": "A", "n": 786, "beta": -0.0018375488857312425, "se": 0.06567382775346664, "p": 0.9776853364768808}, "rs44701210346": {"effect_allele": "T", "n": 791, "beta": -0.08904392730859387, "se": 0.056140571303672754, "p": 0.11312292426520629}, "rs58899560528": {"effect_allele": "A", "n": 797, "beta": 0.06405424987908666, "se": 0.053951238361585545, "p": 0.2354816495624279}, "rs63106110559": {"effect_allele": "C", "n": 792, "beta": -0.04091826924856278, "se": 0.07020773961396796, "p": 0.5601840391193411}, "rs70616550561": {"effect_allele": "T", "n": 795, "beta": 0.12003036188635138, "se": 0.08452617255150144, "p": 0.1559926762126113}, "rs36551950578": {"effect_allele": "C", "n": 792, "beta": 0.008370097379301888, "se": 0.07548530856221243, "p": 0.9117368762814506}, "rs75447850655": {"effect_allele": "G", "n": 794, "beta": 0.007989528138644042, "se": 0.05591469314183149, "p": 0.8864154054450131}, "rs31187370708": {"effect_allele": "T", "n": 791, "beta": 0.09819158079700839, "se": 0.09934137488971514, "p": 0.3232494795015004}, "rs83124560735": {"effect_allele": "A", "n": 790, "beta": -0.13793414573476653, "se": 0.1781594241245648, "p": 0.4390361786213798}, "rs17277240739": {"effect_allele": "A", "n": 791, "beta": -0.02859442041062449, "se": 0.054691726550808895, "p": 0.6012411647006614}, "rs82196830786": {"effect_allele": "A", "n": 795, "beta": 0.11786878886003097, "se": 0.08600460879081148, "p": 0.17092355429533956}, "rs57957990877": {"effect_allele": "T", "n": 793, "beta": -0.04203940264883925, "se": 0.05702208668083782, "p": 0.46119202117466246}, "rs82065180880": {"effect_allele": "C", "n": 794, "beta": -0.11980845681231563, "se": 0.0741532334061659, "p": 0.10656317153207844}, "rs12167510947": {"effect_allele": "C", "n": 792, "beta": 0.010316794578262806, "se": 0.05479272067974429, "p": 0.8506998623848311}, "rs42928930951": {"effect_allele": "T", "n": 797, "beta": -0.013297914457758204, "se": 0.05589219834419583, "p": 0.8120043225885333}, "rs16512100996": {"effect_allele": "A", "n": 793, "beta": 0.0019472855724530828, "se": 0.06435273773959152, "p": 0.975867739042253}, "rs78072071063": {"effect_allele": "C", "n": 796, "beta": 0.472644285125338, "se": 0.0970324010454183, "p": 1.3423121295013875e-06}, "rs73015091080": {"effect_allele": "T", "n": 792, "beta": -0.008044197565556311, "se": 0.056361896039735924, "p": 0.886544800268066}, "rs67610241116": {"effect_allele": "C", "n": 794, "beta": 0.007303356190298184, "se": 0.056947310215283216, "p": 0.8979858329025048}, "rs25491291200": {"effect_allele": "A", "n": 788, "beta": 0.004178079507923793, "se": 0.05772406314385673, "p": 0.9423178930683312}, "rs82613911278": {"effect_allele": "A", "n": 791, "beta": -0.015494778027515987, "se": 0.05744648874909645, "p": 0.7874425735402943}, "rs29731621290": {"effect_allele": "G", "n": 792, "beta": 0.31508070221471396, "se": 0.054002227161225186, "p": 7.886602883421724e-09}, "rs19758151321": {"effect_allele": "A", "n": 786, "beta": 0.29331631752753634, "se": 0.053913355109166436, "p": 7.121422714708168e-08}, "rs40821271387": {"effect_allele": "T", "n": 790, "beta": -0.014501143308409506, "se": 0.09174123141635121, "p": 0.8744458234374981}, "rs54939661475": {"effect_allele": "A", "n": 791, "beta": 0.01587811828829534, "se": 0.0681566260237435, "p": 0.815849355356547}, "rs23159001495": {"effect_allele": "C", "n": 796, "beta": -0.016203308204629372, "se": 0.055823954018005044, "p": 0.7716957955055445}}}]')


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
