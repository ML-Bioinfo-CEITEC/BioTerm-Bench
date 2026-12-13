#!/usr/bin/env python3
"""Grader for statgen-gwas-b. The answer key is embedded below (never visible to the agent)."""
import csv, json, math, os, sys
OUT = os.environ.get("BT_OUT", "/app/output")
SPEC = json.loads('[{"type": "json", "file": "lead.json", "fields": {"variant_id": ["rs18861210337", {"kind": "str"}], "effect_allele": ["A", {"kind": "str"}], "n": [738, {"kind": "int"}], "beta": [0.30154748796871866, {"rtol": 0.0001, "atol": 1e-07}], "se": [0.06462657468073194, {"rtol": 0.0001, "atol": 1e-07}], "p": [3.655233683984079e-06, {"kind": "log10p", "atol": 0.01}]}}, {"type": "rows", "file": "gwas.tsv", "id_col": "variant_id", "cols": {"effect_allele": {"kind": "str"}, "n": {"kind": "int"}, "beta": {"rtol": 0.0001, "atol": 1e-07}, "se": {"rtol": 0.0001, "atol": 1e-07}, "p": {"kind": "log10p", "atol": 0.01}}, "expected": {"rs55051740007": {"effect_allele": "T", "n": 735, "beta": -0.031447008344010825, "se": 0.07212942513464848, "p": 0.6629808075890837}, "rs22312520029": {"effect_allele": "T", "n": 739, "beta": 0.009996630453702032, "se": 0.054686045299596066, "p": 0.8550054663409004}, "rs39580640036": {"effect_allele": "C", "n": 737, "beta": -0.03833439129167092, "se": 0.08349811850418418, "p": 0.6462961073185847}, "rs88911220051": {"effect_allele": "C", "n": 734, "beta": -0.0817584226100417, "se": 0.05383761800506357, "p": 0.12929686643527064}, "rs82739640210": {"effect_allele": "T", "n": 740, "beta": -0.22300833323994534, "se": 0.1558716348597892, "p": 0.15293899717355205}, "rs11114310226": {"effect_allele": "C", "n": 735, "beta": -0.015701018044434814, "se": 0.05812382446877095, "p": 0.787136728624058}, "rs77845240282": {"effect_allele": "T", "n": 741, "beta": -0.07011314123865921, "se": 0.0933449641874491, "p": 0.45282299618668925}, "rs71702560299": {"effect_allele": "C", "n": 740, "beta": 0.5401510498476749, "se": 0.11640645517734624, "p": 4.125412437433606e-06}, "rs18861210337": {"effect_allele": "A", "n": 738, "beta": 0.30154748796871866, "se": 0.06462657468073194, "p": 3.655233683984079e-06}, "rs59774420418": {"effect_allele": "T", "n": 737, "beta": 0.05955486194844724, "se": 0.057135190527189884, "p": 0.2975959629531802}, "rs73599530469": {"effect_allele": "A", "n": 739, "beta": 0.1333429293799819, "se": 0.06950233493963555, "p": 0.055432973042160064}, "rs14912230474": {"effect_allele": "T", "n": 736, "beta": -0.13303424059042482, "se": 0.06565528529839179, "p": 0.04310398131774689}, "rs16992260491": {"effect_allele": "C", "n": 738, "beta": -0.00366210213538057, "se": 0.055256282702271065, "p": 0.9471771976813099}, "rs8713450630": {"effect_allele": "C", "n": 736, "beta": 0.18277001361773473, "se": 0.057833970688643765, "p": 0.0016417685655294577}, "rs90941820649": {"effect_allele": "C", "n": 738, "beta": -0.08259667870165668, "se": 0.05987450195504467, "p": 0.16816524034754987}, "rs2536930653": {"effect_allele": "T", "n": 738, "beta": -0.025811573289553674, "se": 0.10472274739446538, "p": 0.8053837833747371}, "rs7199060683": {"effect_allele": "C", "n": 739, "beta": 0.014931096991293271, "se": 0.05342648919593345, "p": 0.7799634843806624}, "rs21862600883": {"effect_allele": "A", "n": 735, "beta": 0.09838993735765504, "se": 0.07149451094694846, "p": 0.1691881360306165}, "rs33125040948": {"effect_allele": "C", "n": 740, "beta": -0.02930569178440915, "se": 0.05340015395238403, "p": 0.5833145350832214}, "rs40070231022": {"effect_allele": "T", "n": 736, "beta": 0.018617458498366, "se": 0.05630676086722922, "p": 0.7410092630025682}, "rs71481401055": {"effect_allele": "A", "n": 736, "beta": -0.07093965183926816, "se": 0.05965462619925197, "p": 0.23476051061173497}, "rs86324781073": {"effect_allele": "T", "n": 741, "beta": 0.08643251779143239, "se": 0.07468590589807678, "p": 0.24753592246406497}, "rs82723081099": {"effect_allele": "A", "n": 737, "beta": 0.05531330336681671, "se": 0.07473431784421045, "p": 0.45945849768774755}, "rs32015371141": {"effect_allele": "G", "n": 739, "beta": -0.025085153041040822, "se": 0.06034375973436247, "p": 0.6777488193379663}, "rs48565941142": {"effect_allele": "C", "n": 738, "beta": -0.008135781619205532, "se": 0.07935981785791445, "p": 0.9183740393769069}, "rs16282901221": {"effect_allele": "T", "n": 735, "beta": -0.02493773063613018, "se": 0.08617580322260476, "p": 0.7723717616741949}, "rs44245921293": {"effect_allele": "G", "n": 737, "beta": -0.00829433915787475, "se": 0.06146293277941377, "p": 0.8926898351748255}, "rs86034591459": {"effect_allele": "T", "n": 737, "beta": -0.08889465481115373, "se": 0.06435534441535755, "p": 0.16760817959792593}}}]')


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
