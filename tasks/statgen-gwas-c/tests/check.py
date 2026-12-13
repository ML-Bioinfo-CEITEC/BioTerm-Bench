#!/usr/bin/env python3
"""Grader for statgen-gwas-c. The answer key is embedded below (never visible to the agent)."""
import csv, json, math, os, sys
OUT = os.environ.get("BT_OUT", "/app/output")
SPEC = json.loads('[{"type": "json", "file": "lead.json", "fields": {"variant_id": ["rs50237120015", {"kind": "str"}], "effect_allele": ["A", {"kind": "str"}], "n": [736, {"kind": "int"}], "beta": [-0.33382953240926516, {"rtol": 0.0001, "atol": 1e-07}], "se": [0.04200384212679183, {"rtol": 0.0001, "atol": 1e-07}], "p": [7.265852868183121e-15, {"kind": "log10p", "atol": 0.01}]}}, {"type": "rows", "file": "gwas.tsv", "id_col": "variant_id", "cols": {"effect_allele": {"kind": "str"}, "n": {"kind": "int"}, "beta": {"rtol": 0.0001, "atol": 1e-07}, "se": {"rtol": 0.0001, "atol": 1e-07}, "p": {"kind": "log10p", "atol": 0.01}, "eaf": {"rtol": 0.0001, "atol": 1e-06}}, "expected": {"rs8105980003": {"effect_allele": "A", "n": 737, "beta": -0.012010799266505796, "se": 0.03920087896439567, "p": 0.7593946316575105, "eaf": 0.45658073270013566}, "rs50237120015": {"effect_allele": "A", "n": 736, "beta": -0.33382953240926516, "se": 0.04200384212679183, "p": 7.265852868183121e-15, "eaf": 0.2710597826086957}, "rs74399910023": {"effect_allele": "A", "n": 734, "beta": 0.12891968552680963, "se": 0.05885487603092581, "p": 0.028808542269721876, "eaf": 0.13010899182561309}, "rs16934380059": {"effect_allele": "T", "n": 736, "beta": -0.025227573080621173, "se": 0.04351786582752114, "p": 0.5622926634146755, "eaf": 0.30570652173913043}, "rs71738210135": {"effect_allele": "C", "n": 738, "beta": -0.04535941262672641, "se": 0.04417395152261904, "p": 0.30483865325313836, "eaf": 0.28523035230352306}, "rs5982610182": {"effect_allele": "C", "n": 735, "beta": 0.030332579129381292, "se": 0.05737072031853431, "p": 0.5971671768057153, "eaf": 0.13129251700680272}, "rs64740130249": {"effect_allele": "C", "n": 741, "beta": -0.008758671193075144, "se": 0.045648947323526215, "p": 0.8478971901868798, "eaf": 0.3367071524966262}, "rs74646470280": {"effect_allele": "A", "n": 737, "beta": 0.12202582707687332, "se": 0.04548065291270112, "p": 0.00746175672595575, "eaf": 0.2700135685210312}, "rs72578130308": {"effect_allele": "C", "n": 732, "beta": 0.08779211076540656, "se": 0.03937837449235203, "p": 0.026090841133434017, "eaf": 0.46789617486338797}, "rs37223070445": {"effect_allele": "G", "n": 735, "beta": -0.03906396478744636, "se": 0.04110092803852115, "p": 0.3422054667553683, "eaf": 0.4258503401360544}, "rs84534590470": {"effect_allele": "G", "n": 733, "beta": 0.22107761940249238, "se": 0.040792629118968006, "p": 8.147253432980563e-08, "eaf": 0.3315143246930423}, "rs55028480584": {"effect_allele": "A", "n": 740, "beta": -0.02131628254476573, "se": 0.04949646612760817, "p": 0.6668407550606519, "eaf": 0.19864864864864865}, "rs80034130621": {"effect_allele": "A", "n": 739, "beta": -0.055240035940091976, "se": 0.050845993797293786, "p": 0.27765291021027516, "eaf": 0.17658998646820026}, "rs60692630625": {"effect_allele": "T", "n": 731, "beta": -0.10742403923870267, "se": 0.044481430945824595, "p": 0.01598168993344572, "eaf": 0.22913816689466482}, "rs54284310801": {"effect_allele": "T", "n": 741, "beta": -0.16920934981626176, "se": 0.055760676490718274, "p": 0.0024942451160379878, "eaf": 0.13765182186234817}, "rs45634730843": {"effect_allele": "G", "n": 736, "beta": -0.01275635669573173, "se": 0.049352346244552876, "p": 0.7961134592562151, "eaf": 0.19157608695652173}, "rs55319570859": {"effect_allele": "G", "n": 738, "beta": 0.03605319593685821, "se": 0.05142885271467599, "p": 0.4835079698185964, "eaf": 0.18157181571815717}, "rs74770490947": {"effect_allele": "T", "n": 740, "beta": 0.03491883449731694, "se": 0.03902518951378333, "p": 0.3712013306881868, "eaf": 0.46756756756756757}, "rs16438670965": {"effect_allele": "T", "n": 729, "beta": 0.03631870026854217, "se": 0.04947328604228642, "p": 0.46312266883605, "eaf": 0.4663923182441701}, "rs35949631003": {"effect_allele": "C", "n": 740, "beta": 0.0004242624993882087, "se": 0.04216847576781015, "p": 0.9919752643192753, "eaf": 0.46959459459459457}, "rs17851971010": {"effect_allele": "G", "n": 740, "beta": -0.03817572472940214, "se": 0.04526137102285809, "p": 0.39925284097931557, "eaf": 0.34256756756756757}, "rs68490391030": {"effect_allele": "G", "n": 738, "beta": 0.09641358527802632, "se": 0.0587699666529735, "p": 0.10132806323584337, "eaf": 0.1565040650406504}, "rs17506591096": {"effect_allele": "A", "n": 736, "beta": 0.0006556110972605949, "se": 0.04178164644355342, "p": 0.9874849263062063, "eaf": 0.4273097826086957}, "rs66403551173": {"effect_allele": "C", "n": 740, "beta": 0.048158095713429175, "se": 0.04264927733768816, "p": 0.2591989086200079, "eaf": 0.2993243243243243}, "rs65108911283": {"effect_allele": "A", "n": 740, "beta": -0.05070401003628277, "se": 0.0424150498427554, "p": 0.23230921923702416, "eaf": 0.31689189189189193}, "rs3707591341": {"effect_allele": "G", "n": 735, "beta": 0.15709990391595208, "se": 0.04503467409197007, "p": 0.0005152157036850789, "eaf": 0.3122448979591837}, "rs90262351348": {"effect_allele": "A", "n": 736, "beta": 0.0634262413467801, "se": 0.07570257334776564, "p": 0.4023992933056805, "eaf": 0.07065217391304346}, "rs24365121426": {"effect_allele": "G", "n": 735, "beta": 0.028086099557016124, "se": 0.04709108755423512, "p": 0.5510803871246313, "eaf": 0.2714285714285714}, "rs69923621439": {"effect_allele": "A", "n": 737, "beta": 0.0936883257018913, "se": 0.04102762347100784, "p": 0.02268607269448143, "eaf": 0.4233378561736771}}}]')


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
    got -= {"variant_id", "sample", "sample_id", "IID", "id", "ID"} - exp  # tolerate a header line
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
