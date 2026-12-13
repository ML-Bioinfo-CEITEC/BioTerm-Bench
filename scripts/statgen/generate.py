#!/usr/bin/env python3
"""Generate the statistical-genetics candidate tasks for BioTerm-Bench v1.1.

All data are synthetic (Balding-Nichols populations, numpy), so there are no licensing
questions and the answer key is exact. For every task this writes data/, instruction.md,
solution/solve.sh (reflib.py embedded verbatim + task code), tests/check.py (answer key
embedded, nothing mounted from gold/), and validates locally:
  * the oracle passes the grader,
  * a plausible-but-wrong solution FAILS the grader.

    python3 scripts/statgen/generate.py            # write all candidates + validate
"""
from __future__ import annotations

import gzip
import json
import os
import shutil
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import reflib as R  # noqa: E402

REPO = HERE.parent.parent
TASKS = REPO / "tasks"
REFLIB_SRC = (HERE / "reflib.py").read_text()

# --------------------------------------------------------------------------------- simulation
BASES = "ACGT"


def make_variants(rng, m, start=16_000_000, span=30_000_000, palindromic_ok=True):
    pos = np.sort(rng.choice(np.arange(start, start + span), size=m, replace=False))
    out = []
    for i, p in enumerate(pos):
        while True:
            ref, alt = rng.choice(list(BASES), 2, replace=False)
            if palindromic_ok or {ref, alt} not in ({"A", "T"}, {"C", "G"}):
                break
        out.append({"chrom": "22", "pos": int(p), "id": f"rs{100000 + int(rng.integers(0, 9_000_000))}{i:04d}",
                    "ref": str(ref), "alt": str(alt), "multiallelic": False})
    return out


def pop_freqs(rng, m, npop, F=0.06, lo=0.05, hi=0.95):
    anc = rng.uniform(lo, hi, size=m)
    a = anc * (1 - F) / F
    b = (1 - anc) * (1 - F) / F
    return np.clip(np.stack([rng.beta(a, b) for _ in range(npop)], axis=1), 0.005, 0.995), anc


def genotypes(rng, freqs, pops):
    """freqs: m x npop; pops: n labels -> G (m x n) float."""
    return rng.binomial(2, freqs[:, pops]).astype(float)


def add_missing(rng, G, rate):
    G = G.copy()
    G[rng.random(G.shape) < rate] = np.nan
    return G


def write_vcf(path, samples, variants, G):
    with gzip.open(path, "wt") as fh:
        fh.write("##fileformat=VCFv4.2\n##contig=<ID=22>\n")
        fh.write('##FORMAT=<ID=GT,Number=1,Type=String,Description="Genotype">\n')
        fh.write("#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\t" + "\t".join(samples) + "\n")
        code = {0.0: "0/0", 1.0: "0/1", 2.0: "1/1"}
        for v, row in zip(variants, G):
            gts = ["./." if np.isnan(x) else code[float(x)] for x in row]
            if v.get("multiallelic"):
                gts = ["./." if np.isnan(x) else ("0/1" if x == 1 else ("1/2" if x == 2 else "0/0")) for x in row]
            fh.write(f"{v['chrom']}\t{v['pos']}\t{v['id']}\t{v['ref']}\t{v['alt']}\t.\tPASS\t.\tGT\t" + "\t".join(gts) + "\n")


def write_rows(path, header, rows, delim="\t"):
    with open(path, "w") as fh:
        fh.write(delim.join(header) + "\n")
        for r in rows:
            fh.write(delim.join(R.fmt(x) for x in r) + "\n")


# --------------------------------------------------------------------------------- task writer
DOCKERFILE = "FROM bioterm-base:v1\nRUN mkdir -p /app/output\n"
COMPOSE = "services:\n  main:\n    volumes:\n      - ../data:/app/data:ro\n"
TEST_SH = """#!/usr/bin/env bash
set -euo pipefail
mkdir -p /logs/verifier
if python3 /tests/check.py; then echo 1 > /logs/verifier/reward.txt; else echo 0 > /logs/verifier/reward.txt; fi
"""
TASK_TOML = """version = "1.0"

[metadata]
author_name  = "Petr Simecek"
author_email = "simecek@mail.muni.cz"
difficulty   = "{difficulty}"
category     = "statgen"
tags         = [{tags}]

[verifier]
timeout_sec = 120.0

[agent]
timeout_sec = {agent_timeout}

[environment]
build_timeout_sec = 600.0
docker_image      = "bioterm-base:v1"
cpus              = 2
memory            = "4G"
storage           = "5G"
"""
ENV_NOTE = ("Python 3 (numpy, scipy, pandas), R and bcftools are installed; there is no internet access "
            "and no PLINK.")

CHECK_PY = r'''#!/usr/bin/env python3
"""Grader for {name}. The answer key is embedded below (never visible to the agent)."""
import csv, json, math, os, sys
OUT = os.environ.get("BT_OUT", "/app/output")
SPEC = json.loads({spec!r})


def fail(msg):
    print("FAIL: " + msg, file=sys.stderr)
    sys.exit(1)


def path(f):
    p = os.path.join(OUT, f)
    if not os.path.exists(p):
        fail(f"missing output {{f}}")
    return p


def lines(f):
    return [l.strip() for l in open(path(f)) if l.strip()]


def table(f):
    rows = list(csv.DictReader(open(path(f)), delimiter="\t"))
    if not rows:
        fail(f"{{f}}: no rows")
    return rows


def num(x, where):
    try:
        v = float(x)
    except (TypeError, ValueError):
        fail(f"{{where}}: {{x!r}} is not a number")
    if math.isnan(v):
        fail(f"{{where}}: NaN")
    return v


def close(got, exp, rtol, atol):
    return abs(got - exp) <= max(atol, rtol * abs(exp))


def check_set(c):
    got = set(lines(c["file"])) if not c.get("column") else {{r[c["column"]].strip() for r in table(c["file"])}}
    exp = set(c["expected"])
    got -= {{"variant_id", "sample", "sample_id", "IID", "id", "ID"}} - exp  # tolerate a header line
    if got != exp:
        fail(f"{{c['file']}}: {{len(got - exp)}} unexpected, {{len(exp - got)}} missing "
             f"(e.g. extra {{sorted(got - exp)[:3]}}, missing {{sorted(exp - got)[:3]}})")


def check_pcs(c):
    rows = table(c["file"])
    idc = c["id_col"]
    for col in [idc] + c["pc_cols"]:
        if col not in rows[0]:
            fail(f"{{c['file']}}: column {{col}} missing")
    got = {{r[idc].strip(): r for r in rows}}
    if set(got) != set(c["expected"]):
        fail(f"{{c['file']}}: sample set differs ({{len(set(got) ^ set(c['expected']))}} mismatches)")
    ids = sorted(c["expected"])
    for k, col in enumerate(c["pc_cols"]):
        a = [num(got[i][col], f"{{c['file']}}:{{i}}:{{col}}") for i in ids]
        b = [c["expected"][i][k] for i in ids]
        ma, mb = sum(a) / len(a), sum(b) / len(b)
        sab = sum((x - ma) * (y - mb) for x, y in zip(a, b))
        saa = sum((x - ma) ** 2 for x in a)
        sbb = sum((y - mb) ** 2 for y in b)
        r = sab / math.sqrt(saa * sbb) if saa > 0 and sbb > 0 else 0.0
        if abs(r) < c["min_abs_corr"]:
            fail(f"{{c['file']}}: {{col}} |corr| with reference = {{abs(r):.4f}} < {{c['min_abs_corr']}}")


def check_labels(c):
    rows = table(c["file"])
    got = {{r[c["id_col"]].strip(): r[c["label_col"]].strip() for r in rows}}
    if set(got) != set(c["expected"]):
        fail(f"{{c['file']}}: sample set differs")
    agree = sum(got[k] == v for k, v in c["expected"].items()) / len(c["expected"])
    if agree < c["min_agreement"]:
        fail(f"{{c['file']}}: label agreement {{agree:.3f}} < {{c['min_agreement']}}")


def check_rows(c):
    rows = table(c["file"])
    idc = c["id_col"]
    got = {{}}
    for r in rows:
        if idc not in r:
            fail(f"{{c['file']}}: column {{idc}} missing")
        got[r[idc].strip()] = r
    if c.get("exact_ids") and set(got) != set(c["expected"]):
        fail(f"{{c['file']}}: id set differs ({{len(set(got) - set(c['expected']))}} extra, "
             f"{{len(set(c['expected']) - set(got))}} missing)")
    for key, exp in c["expected"].items():
        if key not in got:
            fail(f"{{c['file']}}: row {{key}} missing")
        for col, rule in c["cols"].items():
            if col not in got[key]:
                fail(f"{{c['file']}}: column {{col}} missing")
            v = got[key][col].strip()
            check_value(f"{{c['file']}}:{{key}}:{{col}}", v, exp[col], rule)


def check_value(where, v, exp, rule):
    kind = rule.get("kind", "num")
    if kind == "str":
        if v.upper() != str(exp).upper():
            fail(f"{{where}}: got {{v!r}}, expected {{exp!r}}")
    elif kind == "int":
        if int(round(num(v, where))) != int(exp):
            fail(f"{{where}}: got {{v}}, expected {{exp}}")
    elif kind == "log10p":
        g = num(v, where)
        if g <= 0:
            fail(f"{{where}}: p-value {{v}} not positive")
        if abs(-math.log10(g) - (-math.log10(exp))) > max(rule.get("atol", 0.01), 1e-3 * -math.log10(exp)):
            fail(f"{{where}}: p={{v}}, expected {{exp:.6g}}")
    else:
        if not close(num(v, where), exp, rule.get("rtol", 1e-4), rule.get("atol", 1e-6)):
            fail(f"{{where}}: got {{v}}, expected {{exp:.10g}}")


def check_json(c):
    try:
        d = json.load(open(path(c["file"])))
    except ValueError as e:
        fail(f"{{c['file']}}: not valid JSON ({{e}})")
    for k, (exp, rule) in c["fields"].items():
        if k not in d:
            fail(f"{{c['file']}}: key {{k}} missing")
        check_value(f"{{c['file']}}:{{k}}", str(d[k]), exp, rule)


for c in SPEC:
    {{"set": check_set, "pcs": check_pcs, "labels": check_labels, "rows": check_rows, "json": check_json}}[c["type"]](c)
print("PASS")
'''


def write_task(name, *, difficulty, tags, instruction, data, solve_main, wrong_main, spec, agent_timeout=1200.0):
    d = TASKS / name
    if d.exists():
        shutil.rmtree(d)
    for sub in ("data", "environment", "solution", "tests"):
        (d / sub).mkdir(parents=True)
    for fname, writer in data.items():
        writer(d / "data" / fname)
    (d / "environment" / "Dockerfile").write_text(DOCKERFILE)
    (d / "environment" / "docker-compose.yaml").write_text(COMPOSE)
    (d / "tests" / "test.sh").write_text(TEST_SH)
    (d / "tests" / "check.py").write_text(CHECK_PY.format(name=name, spec=json.dumps(spec)))
    text = "\n".join(l[8:] if l.startswith(" " * 8) else l for l in instruction.strip("\n").splitlines())
    (d / "instruction.md").write_text(text.strip() + "\n\n" + ENV_NOTE + "\n")
    (d / "task.toml").write_text(TASK_TOML.format(difficulty=difficulty, agent_timeout=agent_timeout,
                                                  tags=", ".join(f'"{t}"' for t in tags)))
    solve = ("#!/usr/bin/env bash\n# Oracle: reference implementation (scripts/statgen/reflib.py) + task code.\n"
             "set -euo pipefail\nmkdir -p /app/output\ncat > /tmp/reflib.py <<'REFLIB'\n" + REFLIB_SRC +
             "REFLIB\npython3 - <<'PY'\nimport sys; sys.path.insert(0, '/tmp')\n" + PRELUDE +
             textwrap.dedent(solve_main) + "\nPY\n")
    (d / "solution" / "solve.sh").write_text(solve)
    for f in (d / "tests" / "test.sh", d / "solution" / "solve.sh"):
        f.chmod(0o755)
    validate(name, d, solve_main, wrong_main)


PRELUDE = """import json, os
import numpy as np
import reflib as R
DATA = os.environ.get("BT_DATA", "/app/data")
OUT = os.environ.get("BT_OUT", "/app/output")
os.makedirs(OUT, exist_ok=True)
"""


def run_local(code, data_dir):
    out = Path(tempfile.mkdtemp(prefix="statgen-"))
    env = dict(os.environ, BT_DATA=str(data_dir), BT_OUT=str(out), PYTHONPATH=str(HERE))
    r = subprocess.run([sys.executable, "-c", PRELUDE + textwrap.dedent(code)], env=env,
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr[-2000:])
    return out


def grade(task_dir, out):
    r = subprocess.run([sys.executable, str(task_dir / "tests" / "check.py")],
                       env=dict(os.environ, BT_OUT=str(out)), capture_output=True, text=True)
    return r.returncode == 0, (r.stdout + r.stderr).strip()


def validate(name, d, solve_main, wrong_main):
    oracle_out = run_local(solve_main, d / "data")
    ok, msg = grade(d, oracle_out)
    assert ok, f"{name}: ORACLE FAILS: {msg}"
    # reference outputs for the repo convention (gold/ is never mounted; the grader embeds its own key)
    shutil.copytree(oracle_out, d / "gold", dirs_exist_ok=True)
    for label, code in wrong_main.items():
        assert textwrap.dedent(code) != textwrap.dedent(solve_main), f"{name}: wrong '{label}' identical to oracle"
        bad, msg = grade(d, run_local(code, d / "data"))
        assert not bad, f"{name}: wrong solution '{label}' PASSES the grader"
        print(f"  {name}: wrong '{label}' rejected -> {msg[:110]}")
    print(f"OK {name}: oracle passes")


# --------------------------------------------------------------------------------- shared code
def sample_ids(n, prefix="S"):
    return [f"{prefix}{i:04d}" for i in range(1, n + 1)]


def qc_cohort(seed, n_good=600, n_bad=12, m=3000, npop=3):
    """Cohort with failing samples, borderline / high-missingness / rare / HWE-violating variants."""
    rng = np.random.default_rng(seed)
    variants = make_variants(rng, m)
    freqs, _ = pop_freqs(rng, m, npop, F=0.08)
    n = n_good + n_bad
    pops = rng.integers(0, npop, size=n)
    G = genotypes(rng, freqs, pops)
    G = add_missing(rng, G, 0.003)
    bad = rng.choice(n, n_bad, replace=False)
    G[:, bad] = add_missing(rng, G[:, bad], 0.25)
    good = np.setdiff1d(np.arange(n), bad)
    idx = rng.permutation(m)
    border, high, rare, hwe = idx[:60], idx[60:100], idx[100:250], idx[250:275]
    for i in border:  # ~1% missing among good samples; missing in every bad sample
        G[i, good] = np.where(rng.random(len(good)) < 0.01, np.nan, G[i, good])
        G[i, bad] = np.nan
    for i in high:
        G[i] = np.where(rng.random(n) < 0.05, np.nan, G[i])
    for i in rare:
        G[i] = np.where(np.isnan(G[i]), np.nan, rng.binomial(2, rng.uniform(0.002, 0.03), size=n))
    for i in hwe:  # heterozygote excess
        G[i] = np.where(np.isnan(G[i]), np.nan, np.where(rng.random(n) < 0.7, 1, G[i]))
    return rng, variants, G, pops


def gwas_world(seed, n=800, m=1500, npop=3, miss=0.01, lead_alt_major=False):
    rng = np.random.default_rng(seed)
    variants = make_variants(rng, m)
    freqs, _ = pop_freqs(rng, m, npop, F=0.08)
    pops = rng.integers(0, npop, size=n)
    # one strongly differentiated, non-causal variant (stratification trap)
    strat = int(rng.integers(0, m))
    freqs[strat] = [0.1, 0.5, 0.9]
    G = genotypes(rng, freqs, pops)
    causal = rng.choice(np.setdiff1d(np.arange(m), [strat]), 3, replace=False)
    if lead_alt_major:  # lead causal variant has ALT as the major allele
        freqs[causal[0]] = [0.72, 0.74, 0.76]
        G[causal[0]] = rng.binomial(2, freqs[causal[0], pops])
    effects = [0.45, 0.30, 0.22]
    age = rng.integers(40, 75, size=n).astype(float)
    sex = rng.integers(0, 2, size=n).astype(float)
    pop_shift = np.array([0.0, 0.7, 1.4])[pops]
    y = sum(e * G[c] for e, c in zip(effects, causal)) + 0.03 * age + 0.4 * sex + pop_shift + rng.normal(0, 1, n)
    G = add_missing(rng, G, miss)
    pcs, *_ = R.pca_scores(G, 4)
    return rng, variants, G, pops, y, age, sex, pcs, causal, strat


# --------------------------------------------------------------------------------- QC / PCA
QC_RULES = """\
1. Sample filter: keep samples with call rate >= 0.95 across all variants.
2. Variant filters, computed on the samples kept in step 1 only (apply all three at once):
   call rate >= 0.98, minor allele frequency >= 0.05, and Hardy-Weinberg p-value >= 1e-6 from a
   1-df chi-square test (observed vs expected genotype counts from the allele frequency of called
   genotypes, no continuity correction)."""
PCA_RULES = """\
Standardize each genotype (ALT-allele dosage g) as (g - 2p) / sqrt(2p(1-p)), where p is the ALT allele
frequency among called genotypes of the samples in the analysis; set missing values to 0. The PC
scores of sample i are the rows of U*S from the singular value decomposition of the standardized
samples x variants matrix. PC signs are arbitrary."""


def task_qc_a():
    rng, variants, G, _ = qc_cohort(101)
    samples = sample_ids(G.shape[1])
    ks, kv = R.qc_filter(G)
    sc, *_ = R.pca_scores(G[kv][:, ks], 4)
    kept_s = [s for s, k in zip(samples, ks) if k]
    kept_v = [v["id"] for v, k in zip(variants, kv) if k]
    write_task(
        "statgen-qc-pca-a", difficulty="medium", tags=["genotype-qc", "pca", "population-structure"],
        instruction=f"""
        `/app/data/cohort.vcf.gz` contains raw diploid genotypes (GT only) for a study cohort.
        Run genotype QC and compute ancestry principal components:

        {textwrap.indent(QC_RULES, '        ').strip()}
        3. Compute the first 4 principal components on the kept samples and kept variants.
        {textwrap.indent(PCA_RULES, '        ').strip()}

        Write to `/app/output/`: `kept_samples.txt` (one sample ID per line), `kept_variants.txt`
        (one variant ID per line) and `pcs.tsv` with header `sample	PC1	PC2	PC3	PC4`, one row per kept sample.
        """,
        data={"cohort.vcf.gz": lambda p: write_vcf(p, samples, variants, G)},
        solve_main="""
        samples, vs, G = R.read_vcf(f"{DATA}/cohort.vcf.gz")
        ks, kv = R.qc_filter(G)
        sc, *_ = R.pca_scores(G[kv][:, ks], 4)
        kept = [s for s, k in zip(samples, ks) if k]
        open(f"{OUT}/kept_samples.txt", "w").write("\\n".join(kept) + "\\n")
        open(f"{OUT}/kept_variants.txt", "w").write("\\n".join(v["id"] for v, k in zip(vs, kv) if k) + "\\n")
        R.write_tsv(f"{OUT}/pcs.tsv", ["sample", "PC1", "PC2", "PC3", "PC4"], [[s, *r] for s, r in zip(kept, sc)])
        """,
        wrong_main={"variant filters before sample filter": """
        samples, vs, G = R.read_vcf(f"{DATA}/cohort.vcf.gz")
        call, alt, hwe = R.variant_stats(G)
        kv = (call >= 0.98) & (np.minimum(alt, 1 - alt) >= 0.05) & (hwe >= 1e-6)
        ks = R.sample_call_rate(G[kv]) >= 0.95
        sc, *_ = R.pca_scores(G[kv][:, ks], 4)
        kept = [s for s, k in zip(samples, ks) if k]
        open(f"{OUT}/kept_samples.txt", "w").write("\\n".join(kept) + "\\n")
        open(f"{OUT}/kept_variants.txt", "w").write("\\n".join(v["id"] for v, k in zip(vs, kv) if k) + "\\n")
        R.write_tsv(f"{OUT}/pcs.tsv", ["sample", "PC1", "PC2", "PC3", "PC4"], [[s, *r] for s, r in zip(kept, sc)])
        """},
        spec=[{"type": "set", "file": "kept_samples.txt", "expected": kept_s},
              {"type": "set", "file": "kept_variants.txt", "expected": kept_v},
              {"type": "pcs", "file": "pcs.tsv", "id_col": "sample", "pc_cols": ["PC1", "PC2", "PC3", "PC4"],
               "expected": {s: list(map(float, r)) for s, r in zip(kept_s, sc)}, "min_abs_corr": 0.999}])


def related_cohort(seed):
    rng, variants, G, pops = qc_cohort(seed, n_good=500, n_bad=8)
    n = G.shape[1]
    extra = []
    # 5 duplicates (0.5% discordance) and 8 parent-offspring pairs
    for _ in range(5):
        src = int(rng.integers(0, n))
        g = G[:, src].copy()
        flip = rng.random(len(g)) < 0.005
        g[flip & ~np.isnan(g)] = rng.integers(0, 3, size=int((flip & ~np.isnan(g)).sum()))
        extra.append(g)
    freqs = np.nanmean(G, axis=1) / 2
    for _ in range(8):
        src = int(rng.integers(0, n))
        par = G[:, src]
        from_par = np.where(np.isnan(par), np.nan, rng.binomial(1, np.nan_to_num(par) / 2))
        child = from_par + rng.binomial(1, freqs)
        extra.append(child)
    E = np.column_stack(extra)
    E = add_missing(rng, E, rng.uniform(0.001, 0.02))
    G = np.column_stack([G, E])
    order = rng.permutation(G.shape[1])
    return rng, variants, G[:, order]


def relatedness_pipeline(G):
    ks, kv = R.qc_filter(G)
    idx = np.where(ks)[0]
    phi = R.kinship(G[kv][:, ks])
    callr = R.sample_call_rate(G)
    pairs = [(phi[a, b], idx[a], idx[b]) for a in range(len(idx)) for b in range(a + 1, len(idx))
             if phi[a, b] > 0.177]
    removed = set()
    for _, i, j in sorted(pairs, key=lambda t: -t[0]):
        if i in removed or j in removed:
            continue
        removed.add(min((i, j), key=lambda s: (callr[s], -s)))
    final = np.array([i for i in idx if i not in removed])
    return ks, kv, sorted(removed), final


def task_qc_b():
    rng, variants, G = related_cohort(202)
    samples = sample_ids(G.shape[1])
    ks, kv, removed, final = relatedness_pipeline(G)
    sc, *_ = R.pca_scores(G[kv][:, final], 4)
    write_task(
        "statgen-qc-pca-b", difficulty="hard", tags=["genotype-qc", "relatedness", "kinship", "pca"],
        instruction=f"""
        `/app/data/cohort.vcf.gz` contains raw diploid genotypes (GT only). Some participants are
        duplicates or close relatives. Produce an unrelated, QC'd sample set and its ancestry PCs:

        {textwrap.indent(QC_RULES, '        ').strip()}
        3. Kinship on the kept samples and kept variants: phi_ij = (X^T X)_ij / (2M), where X is the
           standardized variants x samples matrix (defined below) and M the number of kept variants.
        4. Pairs with phi > 0.177 are related. Process related pairs from the highest phi downwards; if
           neither sample of a pair was already removed, remove the one with the lower call rate (call
           rate over all variants in the input file; on a tie remove the sample whose ID sorts later).
        5. First 4 PCs on the remaining samples and the kept variants.

        {textwrap.indent(PCA_RULES, '        ').strip()} The same standardization defines X in step 3.

        Write to `/app/output/`: `removed_related.txt` (removed sample IDs), `kept_samples.txt` (final
        samples), `kept_variants.txt`, and `pcs.tsv` (header `sample	PC1	PC2	PC3	PC4`).
        """,
        data={"cohort.vcf.gz": lambda p: write_vcf(p, samples, variants, G)},
        solve_main="""
        samples, vs, G = R.read_vcf(f"{DATA}/cohort.vcf.gz")
        ks, kv = R.qc_filter(G)
        idx = np.where(ks)[0]
        phi = R.kinship(G[kv][:, ks])
        callr = R.sample_call_rate(G)
        pairs = [(phi[a, b], idx[a], idx[b]) for a in range(len(idx)) for b in range(a + 1, len(idx)) if phi[a, b] > 0.177]
        removed = set()
        for _, i, j in sorted(pairs, key=lambda t: -t[0]):
            if i in removed or j in removed:
                continue
            removed.add(min((i, j), key=lambda s: (callr[s], [-ord(ch) for ch in samples[s]])))
        final = [i for i in idx if i not in removed]
        sc, *_ = R.pca_scores(G[kv][:, final], 4)
        open(f"{OUT}/removed_related.txt", "w").write("\\n".join(samples[i] for i in sorted(removed)) + "\\n")
        open(f"{OUT}/kept_samples.txt", "w").write("\\n".join(samples[i] for i in final) + "\\n")
        open(f"{OUT}/kept_variants.txt", "w").write("\\n".join(v["id"] for v, k in zip(vs, kv) if k) + "\\n")
        R.write_tsv(f"{OUT}/pcs.tsv", ["sample", "PC1", "PC2", "PC3", "PC4"], [[samples[i], *r] for i, r in zip(final, sc)])
        """,
        wrong_main={"remove both members of each related pair": """
        samples, vs, G = R.read_vcf(f"{DATA}/cohort.vcf.gz")
        ks, kv = R.qc_filter(G)
        idx = np.where(ks)[0]
        phi = R.kinship(G[kv][:, ks])
        removed = {int(idx[a]) for a in range(len(idx)) for b in range(len(idx)) if a != b and phi[a, b] > 0.177}
        final = [i for i in idx if i not in removed]
        sc, *_ = R.pca_scores(G[kv][:, final], 4)
        open(f"{OUT}/removed_related.txt", "w").write("\\n".join(samples[i] for i in sorted(removed)) + "\\n")
        open(f"{OUT}/kept_samples.txt", "w").write("\\n".join(samples[i] for i in final) + "\\n")
        open(f"{OUT}/kept_variants.txt", "w").write("\\n".join(v["id"] for v, k in zip(vs, kv) if k) + "\\n")
        R.write_tsv(f"{OUT}/pcs.tsv", ["sample", "PC1", "PC2", "PC3", "PC4"], [[samples[i], *r] for i, r in zip(final, sc)])
        """},
        spec=[{"type": "set", "file": "removed_related.txt", "expected": [samples[i] for i in removed]},
              {"type": "set", "file": "kept_samples.txt", "expected": [samples[i] for i in final]},
              {"type": "set", "file": "kept_variants.txt", "expected": [v["id"] for v, k in zip(variants, kv) if k]},
              {"type": "pcs", "file": "pcs.tsv", "id_col": "sample", "pc_cols": ["PC1", "PC2", "PC3", "PC4"],
               "expected": {samples[i]: list(map(float, r)) for i, r in zip(final, sc)}, "min_abs_corr": 0.999}])


def task_qc_c():
    rng = np.random.default_rng(303)
    m = 2500
    variants = make_variants(rng, m)
    freqs, _ = pop_freqs(rng, m, 3, F=0.08)
    ref_pop = np.repeat([0, 1, 2], 100)
    st_pop = rng.integers(0, 3, size=150)
    Gr = add_missing(rng, genotypes(rng, freqs, ref_pop), 0.002)
    Gs = add_missing(rng, genotypes(rng, freqs, st_pop), 0.01)
    names = ["AFR_like", "EUR_like", "EAS_like"]
    ref_ids = sample_ids(300, "REF")
    st_ids = sample_ids(150, "ST")
    # study file: chr:pos IDs, 40% of shared variants with REF/ALT swapped, 6% variants absent, 4% extra
    in_study = rng.random(m) > 0.06
    swap = (rng.random(m) < 0.40) & in_study
    st_vars, st_rows = [], []
    for i in np.where(in_study)[0]:
        v = dict(variants[i])
        v["id"] = f"22:{v['pos']}"
        g = Gs[i]
        if swap[i]:
            v["ref"], v["alt"] = v["alt"], v["ref"]
            g = 2 - g
        st_vars.append(v)
        st_rows.append(g)
    extra_vars = make_variants(rng, 100, start=50_000_000, span=1_000_000)
    for v in extra_vars:
        v["id"] = f"22:{v['pos']}"
        st_vars.append(v)
        st_rows.append(rng.binomial(2, 0.3, size=150).astype(float))
    order = np.argsort([v["pos"] for v in st_vars])
    st_vars = [st_vars[i] for i in order]
    Gs_file = np.array(st_rows)[order]

    def project(ref_vars, Gr, st_vars, Gs_file):
        key = {(v["pos"]): i for i, v in enumerate(st_vars)}
        rows_r, rows_s = [], []
        for i, v in enumerate(ref_vars):
            j = key.get(v["pos"])
            if j is None:
                continue
            s = st_vars[j]
            if (s["ref"], s["alt"]) == (v["ref"], v["alt"]):
                g = Gs_file[j]
            elif (s["ref"], s["alt"]) == (v["alt"], v["ref"]):
                g = 2 - Gs_file[j]
            else:
                continue
            rows_r.append(Gr[i])
            rows_s.append(g)
        Gr2, Gs2 = np.array(rows_r), np.array(rows_s)
        p = np.nanmean(Gr2, axis=1) / 2
        keep = np.minimum(p, 1 - p) >= 0.05
        Gr2, Gs2 = Gr2[keep], Gs2[keep]
        ref_sc, V, p, _ = R.pca_scores(Gr2, 2)
        Xs, _ = R.standardize(Gs2, p)
        return ref_sc, Xs.T @ V

    ref_sc, st_sc = project(variants, Gr, st_vars, Gs_file)
    cent = np.array([ref_sc[ref_pop == k].mean(axis=0) for k in range(3)])
    lab = [names[int(np.argmin(((cent - s) ** 2).sum(axis=1)))] for s in st_sc]
    write_task(
        "statgen-qc-pca-c", difficulty="hard", tags=["pca", "projection", "ancestry", "allele-harmonization"],
        instruction="""
        Assign ancestry to a study cohort by projecting it onto a labelled reference panel.
        `/app/data/reference.vcf.gz` (variant IDs are rsIDs) and `/app/data/reference_populations.tsv`
        (sample, population) describe the reference; `/app/data/study.vcf.gz` has the study samples
        (variant IDs are CHROM:POS, and the study's REF/ALT coding may differ from the reference's).

        1. Use variants present in both files at the same position with the same two alleles. Where
           REF and ALT are swapped between the files, recode the study dosages to the reference's ALT.
        2. Keep variants with reference minor allele frequency >= 0.05.
        3. PCA on the reference only: standardize reference genotypes as (g - 2p)/sqrt(2p(1-p)) with p the
           reference ALT frequency among called genotypes, missing -> 0; take the first 2 right singular
           vectors V (variants x 2) of the standardized samples x variants matrix.
        4. Project each study sample: standardize its dosages with the *reference* p (missing -> 0) and
           multiply by V. (Reference samples' own scores are U*S, i.e. on the same scale.)
        5. Assign each study sample the population whose reference centroid in (PC1, PC2) is nearest
           (Euclidean). PC signs are arbitrary.

        Write `/app/output/study_pcs.tsv` (header `sample	PC1	PC2`) and `/app/output/study_ancestry.tsv`
        (header `sample	population`), one row per study sample.
        """,
        data={"reference.vcf.gz": lambda p: write_vcf(p, ref_ids, variants, Gr),
              "reference_populations.tsv": lambda p: write_rows(p, ["sample", "population"],
                                                                 [[s, names[k]] for s, k in zip(ref_ids, ref_pop)]),
              "study.vcf.gz": lambda p: write_vcf(p, st_ids, st_vars, Gs_file)},
        solve_main=_SOLVE_QC_C,
        wrong_main={"no REF/ALT harmonization (match on position only)": _SOLVE_QC_C.replace("g = 2 - Gs[j]", "g = Gs[j]")},
        spec=[{"type": "pcs", "file": "study_pcs.tsv", "id_col": "sample", "pc_cols": ["PC1", "PC2"],
               "expected": {s: list(map(float, r)) for s, r in zip(st_ids, st_sc)}, "min_abs_corr": 0.999},
              {"type": "labels", "file": "study_ancestry.tsv", "id_col": "sample", "label_col": "population",
               "expected": dict(zip(st_ids, lab)), "min_agreement": 0.98}])


_SOLVE_QC_C = """
ref_ids, ref_vars, Gr = R.read_vcf(f"{DATA}/reference.vcf.gz")
st_ids, st_vars, Gs = R.read_vcf(f"{DATA}/study.vcf.gz")
labels = {r["sample"]: r["population"] for r in R.read_table(f"{DATA}/reference_populations.tsv")}
key = {v["pos"]: j for j, v in enumerate(st_vars)}
rr, rs = [], []
for i, v in enumerate(ref_vars):
    j = key.get(v["pos"])
    if j is None:
        continue
    s = st_vars[j]
    if (s["ref"], s["alt"]) == (v["ref"], v["alt"]):
        g = Gs[j]
    elif (s["ref"], s["alt"]) == (v["alt"], v["ref"]):
        g = 2 - Gs[j]
    else:
        continue
    rr.append(Gr[i]); rs.append(g)
Gr2, Gs2 = np.array(rr), np.array(rs)
p = np.nanmean(Gr2, axis=1) / 2
keep = np.minimum(p, 1 - p) >= 0.05
ref_sc, V, p, _ = R.pca_scores(Gr2[keep], 2)
Xs, _ = R.standardize(Gs2[keep], p)
st_sc = Xs.T @ V
pops = sorted(set(labels.values()))
lab_arr = np.array([labels[s] for s in ref_ids])
cent = np.array([ref_sc[lab_arr == k].mean(axis=0) for k in pops])
R.write_tsv(f"{OUT}/study_pcs.tsv", ["sample", "PC1", "PC2"], [[s, *r] for s, r in zip(st_ids, st_sc)])
R.write_tsv(f"{OUT}/study_ancestry.tsv", ["sample", "population"],
            [[s, pops[int(np.argmin(((cent - r) ** 2).sum(axis=1)))]] for s, r in zip(st_ids, st_sc)])
"""


# --------------------------------------------------------------------------------- GWAS
GWAS_OUT = """\
Write `/app/output/gwas.tsv` with header `variant_id	effect_allele	n	beta	se	p` (one row per variant;
`variant_id` = the VCF ID column as is; `n` = samples analysed for that variant) and `/app/output/lead.json` with keys `variant_id`,
`effect_allele`, `n`, `beta`, `se`, `p` for the variant with the smallest p-value."""


def gwas_spec(variants, res, causal, strat, rng, eff_allele=None, extra_cols=None):
    lead = int(np.argmin([r["p"] for r in res]))
    pick = sorted(set(list(causal) + [strat, lead] + list(rng.choice(len(variants), 25, replace=False))))
    ea = eff_allele or (lambda i: variants[i]["alt"])
    num = {"rtol": 1e-4, "atol": 1e-7}
    cols = {"effect_allele": {"kind": "str"}, "n": {"kind": "int"}, "beta": num, "se": num,
            "p": {"kind": "log10p", "atol": 0.01}}
    cols.update(extra_cols or {})
    rows = {variants[i]["id"]: {"effect_allele": ea(i), "n": res[i]["n"], "beta": res[i]["beta"],
                                "se": res[i]["se"], "p": res[i]["p"], **({"eaf": res[i].get("eaf")} if extra_cols else {})}
            for i in pick}
    lead_fields = {"variant_id": (variants[lead]["id"], {"kind": "str"}),
                   "effect_allele": (ea(lead), {"kind": "str"}), "n": (res[lead]["n"], {"kind": "int"}),
                   "beta": (res[lead]["beta"], num), "se": (res[lead]["se"], num),
                   "p": (res[lead]["p"], {"kind": "log10p", "atol": 0.01})}
    return [{"type": "json", "file": "lead.json", "fields": lead_fields},
            {"type": "rows", "file": "gwas.tsv", "id_col": "variant_id", "cols": cols, "expected": rows}]


_SOLVE_GWAS_WRITE = """
lead = int(np.argmin([r["p"] for r in res]))
R.write_tsv(f"{OUT}/gwas.tsv", ["variant_id", "effect_allele", "n", "beta", "se", "p"] + EXTRA_H,
            [[v["id"], EA(i), r["n"], r["beta"], r["se"], r["p"]] + EXTRA(i) for i, (v, r) in enumerate(zip(vs, res))])
json.dump({"variant_id": vs[lead]["id"], "effect_allele": EA(lead), "n": res[lead]["n"], "beta": res[lead]["beta"],
           "se": res[lead]["se"], "p": res[lead]["p"]}, open(f"{OUT}/lead.json", "w"), indent=1)
"""


def task_gwas_a():
    rng, variants, G, pops, y, age, sex, pcs, causal, strat = gwas_world(404)
    ids = sample_ids(G.shape[1])
    C = np.column_stack([age, sex, pcs])
    res = R.gwas(G, y, C)
    write_task(
        "statgen-gwas-a", difficulty="medium", tags=["gwas", "linear-regression", "covariates"],
        instruction=f"""
        Run a covariate-adjusted GWAS of a quantitative trait. `/app/data/genotypes.vcf.gz` holds QC'd
        genotypes; `/app/data/pheno_covar.tsv` has columns `IID`, `trait`, `age`, `sex`, `PC1`-`PC4`.

        For every variant fit by ordinary least squares
        `trait ~ 1 + dosage + age + sex + PC1 + PC2 + PC3 + PC4`, where dosage counts the ALT allele.
        Samples with a missing genotype at a variant are left out for that variant only. Report the
        dosage coefficient (beta), its standard error and the two-sided t-test p-value
        (df = n - 8). The effect allele is the ALT allele.

        {GWAS_OUT}
        """,
        data={"genotypes.vcf.gz": lambda p: write_vcf(p, ids, variants, G),
              "pheno_covar.tsv": lambda p: write_rows(p, ["IID", "trait", "age", "sex", "PC1", "PC2", "PC3", "PC4"],
                                                       [[i, y[k], int(age[k]), int(sex[k]), *pcs[k]] for k, i in enumerate(ids)])},
        solve_main=textwrap.dedent("""
        ids, vs, G = R.read_vcf(f"{DATA}/genotypes.vcf.gz")
        rows = {r["IID"]: r for r in R.read_table(f"{DATA}/pheno_covar.tsv")}
        y = np.array([float(rows[i]["trait"]) for i in ids])
        C = np.array([[float(rows[i][c]) for c in ["age", "sex", "PC1", "PC2", "PC3", "PC4"]] for i in ids])
        res = R.gwas(G, y, C)
        EA = lambda i: vs[i]["alt"]; EXTRA_H = []; EXTRA = lambda i: []
        """) + _SOLVE_GWAS_WRITE,
        wrong_main={"no PC/covariate adjustment": textwrap.dedent("""
        ids, vs, G = R.read_vcf(f"{DATA}/genotypes.vcf.gz")
        rows = {r["IID"]: r for r in R.read_table(f"{DATA}/pheno_covar.tsv")}
        y = np.array([float(rows[i]["trait"]) for i in ids])
        C = np.array([[float(rows[i][c]) for c in ["age", "sex"]] for i in ids])
        res = R.gwas(G, y, C)
        EA = lambda i: vs[i]["alt"]; EXTRA_H = []; EXTRA = lambda i: []
        """) + _SOLVE_GWAS_WRITE},
        spec=gwas_spec(variants, res, causal, strat, rng))


def messy_inputs(rng, ids, y, age, sex, pcs, batch):
    n = len(ids)
    no_pheno = set(rng.choice(n, 40, replace=False))
    pheno_rows = []
    for k in rng.permutation(n):
        if k in no_pheno and rng.random() < 0.5:
            continue  # row absent
        val = ("-9" if rng.random() < 0.5 else "NA") if k in no_pheno else R.fmt(y[k])
        pheno_rows.append([f"FAM{k + 1:04d}", ids[k], val])
    for j in range(15):
        pheno_rows.append([f"FAMX{j:03d}", f"X{j:04d}", R.fmt(rng.normal())])
    rest = [k for k in range(n) if k not in no_pheno]
    no_cov = set(rng.choice(rest, 10, replace=False))
    blank_age = set(rng.choice([k for k in rest if k not in no_cov], 5, replace=False))
    cov_rows = []
    for k in rng.permutation(n):
        if k in no_cov:
            continue
        cov_rows.append([ids[k], "" if k in blank_age else int(age[k]), "M" if sex[k] == 1 else "F",
                         f"B{batch[k] + 1}", *[R.fmt(x) for x in pcs[k]]])
    analysed = np.array([k not in no_pheno and k not in no_cov and k not in blank_age for k in range(n)])
    return pheno_rows, cov_rows, analysed


_SOLVE_MESSY = """
ids, vs, G = R.read_vcf(f"{DATA}/genotypes.vcf.gz")
ph = {}
for r in R.read_table(f"{DATA}/phenotype.tsv"):
    v = r["trait"].strip()
    if v not in ("-9", "NA", ""):
        ph[r["IID"].strip()] = float(v)
cov = {}
for r in R.read_table(f"{DATA}/covariates.csv", delim=","):
    if any(r[c].strip() == "" for c in ["age", "sex", "batch", "PC1", "PC2", "PC3", "PC4"]):
        continue
    cov[r["sample_id"].strip()] = [float(r["age"]), 1.0 if r["sex"].strip() == "M" else 0.0,
                                   1.0 if r["batch"].strip() == "B2" else 0.0, 1.0 if r["batch"].strip() == "B3" else 0.0,
                                   *[float(r[c]) for c in ["PC1", "PC2", "PC3", "PC4"]]]
keep = [k for k, i in enumerate(ids) if i in ph and i in cov]
y = np.array([ph[ids[k]] for k in keep])
C = np.array([cov[ids[k]] for k in keep])
Gk = G[:, keep]
"""

MESSY_INSTR = """\
`/app/data/genotypes.vcf.gz` has QC'd genotypes. `/app/data/phenotype.tsv` (columns `FID`, `IID`, `trait`)
and `/app/data/covariates.csv` (columns `sample_id`, `age`, `sex` coded M/F, `batch` B1/B2/B3, `PC1`-`PC4`)
come from different systems: rows are in different orders, `sample_id` equals the VCF sample ID and
`IID`, missing traits are coded `-9` or `NA`, and some samples are absent from one of the files.

Analyse exactly the samples that are in the VCF and have a non-missing trait and complete covariates.
Covariates: age, sex (M = 1, F = 0), batch as indicator variables for B2 and B3 (B1 = reference),
and PC1-PC4. Genotype dosage = number of ALT alleles; samples with a missing genotype at a variant
are left out for that variant only."""


def task_gwas_b():
    rng, variants, G, pops, y, age, sex, pcs, causal, strat = gwas_world(505)
    ids = sample_ids(G.shape[1])
    batch = rng.integers(0, 3, size=len(ids))
    y = y + np.array([0.0, 0.8, -0.6])[batch]
    pheno_rows, cov_rows, analysed = messy_inputs(rng, ids, y, age, sex, pcs, batch)
    C = np.column_stack([age, sex, batch == 1, batch == 2, pcs]).astype(float)
    res = R.gwas(G[:, analysed], y[analysed], C[analysed])
    write_task(
        "statgen-gwas-b", difficulty="hard", tags=["gwas", "sample-join", "covariates", "missing-data"],
        instruction=f"""
        Run a covariate-adjusted GWAS of a quantitative trait.

        {textwrap.indent(MESSY_INSTR, '        ').strip()}

        For every variant fit `trait ~ 1 + dosage + covariates` by ordinary least squares (dosage = ALT
        allele count) and report the dosage beta, its standard error and the two-sided t-test p-value
        (df = n - 10). The effect allele is the ALT allele.

        {GWAS_OUT}
        """,
        data={"genotypes.vcf.gz": lambda p: write_vcf(p, ids, variants, G),
              "phenotype.tsv": lambda p: write_rows(p, ["FID", "IID", "trait"], pheno_rows),
              "covariates.csv": lambda p: write_rows(p, ["sample_id", "age", "sex", "batch", "PC1", "PC2", "PC3", "PC4"],
                                                      cov_rows, delim=",")},
        solve_main=_SOLVE_MESSY + """
res = R.gwas(Gk, y, C)
EA = lambda i: vs[i]["alt"]; EXTRA_H = []; EXTRA = lambda i: []
""" + _SOLVE_GWAS_WRITE,
        wrong_main={"-9/NA treated as missing but batch ignored": _SOLVE_MESSY + """
res = R.gwas(Gk, y, C[:, [0, 1, 4, 5, 6, 7]])
EA = lambda i: vs[i]["alt"]; EXTRA_H = []; EXTRA = lambda i: []
""" + _SOLVE_GWAS_WRITE,
                    "-9 kept as a trait value": _SOLVE_MESSY.replace('if v not in ("-9", "NA", ""):',
                                                                     'if v not in ("NA", ""):') + """
res = R.gwas(Gk, y, C)
EA = lambda i: vs[i]["alt"]; EXTRA_H = []; EXTRA = lambda i: []
""" + _SOLVE_GWAS_WRITE},
        spec=gwas_spec(variants, res, causal, strat, rng))


def task_gwas_c():
    rng, variants, G, pops, y, age, sex, pcs, causal, strat = gwas_world(606, lead_alt_major=True)
    ids = sample_ids(G.shape[1])
    batch = rng.integers(0, 3, size=len(ids))
    y = y + np.array([0.0, 0.8, -0.6])[batch]
    y = np.exp(0.35 * y)  # skewed trait
    pheno_rows, cov_rows, analysed = messy_inputs(rng, ids, y, age, sex, pcs, batch)
    C = np.column_stack([age, sex, batch == 1, batch == 2, pcs]).astype(float)
    yt = R.inverse_normal(y[analysed])
    res = R.gwas(G[:, analysed], yt, C[analysed])
    for r in res:
        if r["alt_freq"] > 0.5:
            r["beta"], r["eaf_flip"] = -r["beta"], True
            r["eaf"] = 1 - r["alt_freq"]
        else:
            r["eaf"] = r["alt_freq"]
    ea = lambda i: variants[i]["ref"] if res[i]["alt_freq"] > 0.5 else variants[i]["alt"]
    lead = int(np.argmin([r["p"] for r in res]))
    assert res[lead]["alt_freq"] > 0.5, "design: lead must have ALT as major allele"
    write_task(
        "statgen-gwas-c", difficulty="hard", tags=["gwas", "inverse-normal", "effect-allele", "sample-join"],
        instruction=f"""
        Run a covariate-adjusted GWAS of a skewed quantitative trait.

        {textwrap.indent(MESSY_INSTR, '        ').strip()}

        Transform the trait of the analysed samples with a rank-based inverse normal transform:
        Phi^-1((r - 3/8) / (n + 1/4)), r = rank (ties averaged), n = number of analysed samples.
        For every variant fit `trait_INT ~ 1 + dosage + covariates` by OLS and report the two-sided
        t-test p-value (df = n - 10). Report effects for the *minor* allele among the samples analysed at
        that variant (if the ALT frequency is above 0.5, the effect allele is REF and the beta changes
        sign). Add a column `eaf` (effect allele frequency) to `gwas.tsv` after `p`.

        {GWAS_OUT}
        """,
        data={"genotypes.vcf.gz": lambda p: write_vcf(p, ids, variants, G),
              "phenotype.tsv": lambda p: write_rows(p, ["FID", "IID", "trait"], pheno_rows),
              "covariates.csv": lambda p: write_rows(p, ["sample_id", "age", "sex", "batch", "PC1", "PC2", "PC3", "PC4"],
                                                      cov_rows, delim=",")},
        solve_main=_SOLVE_MESSY + """
res = R.gwas(Gk, R.inverse_normal(y), C)
for r in res:
    r["eaf"] = 1 - r["alt_freq"] if r["alt_freq"] > 0.5 else r["alt_freq"]
    if r["alt_freq"] > 0.5:
        r["beta"] = -r["beta"]
EA = lambda i: vs[i]["ref"] if res[i]["alt_freq"] > 0.5 else vs[i]["alt"]
EXTRA_H = ["eaf"]; EXTRA = lambda i: [res[i]["eaf"]]
""" + _SOLVE_GWAS_WRITE,
        wrong_main={"ALT allele always reported as effect allele": _SOLVE_MESSY + """
res = R.gwas(Gk, R.inverse_normal(y), C)
EA = lambda i: vs[i]["alt"]
EXTRA_H = ["eaf"]; EXTRA = lambda i: [res[i]["alt_freq"]]
""" + _SOLVE_GWAS_WRITE,
                    "no inverse-normal transform": _SOLVE_MESSY + """
res = R.gwas(Gk, y, C)
for r in res:
    r["eaf"] = 1 - r["alt_freq"] if r["alt_freq"] > 0.5 else r["alt_freq"]
    if r["alt_freq"] > 0.5:
        r["beta"] = -r["beta"]
EA = lambda i: vs[i]["ref"] if res[i]["alt_freq"] > 0.5 else vs[i]["alt"]
EXTRA_H = ["eaf"]; EXTRA = lambda i: [res[i]["eaf"]]
""" + _SOLVE_GWAS_WRITE},
        spec=gwas_spec(variants, res, causal, strat, rng, eff_allele=ea,
                       extra_cols={"eaf": {"rtol": 1e-4, "atol": 1e-6}}))


# --------------------------------------------------------------------------------- PRS
def prs_world(seed, n_target=500, m=1200, n_w=400):
    rng = np.random.default_rng(seed)
    variants = make_variants(rng, m)
    freqs, _ = pop_freqs(rng, m, 1, F=0.02)
    pops = np.zeros(n_target, dtype=int)
    G = genotypes(rng, freqs, pops)
    widx = np.sort(rng.choice(m, n_w, replace=False))
    true_b = rng.normal(0, 0.06, size=n_w)
    est_b = true_b + rng.normal(0, 0.02, size=n_w)
    age = rng.integers(40, 75, size=n_target).astype(float)
    sex = rng.integers(0, 2, size=n_target).astype(float)
    pcs = rng.normal(0, 1, size=(n_target, 4))
    y = (true_b[:, None] * G[widx]).sum(axis=0) + 0.02 * age + 0.3 * sex + 0.2 * pcs[:, 0] + rng.normal(0, 1, n_target)
    G = add_missing(rng, G, 0.01)
    return rng, variants, G, widx, est_b, y, age, sex, pcs


PRS_OUT = """\
Write to `/app/output/`: `used_variants.txt` (IDs of the weight-file variants actually scored, as they
appear in the weight file), `scores.tsv` (header `IID	score`, one row per scored target sample) and
`r2.json` with keys `n` (samples in the R^2 models), `n_variants`, `r2_base`, `r2_full`, `delta_r2`."""
PRS_RULES = """\
The score is the plain sum over used variants of beta x (count of the effect allele); a missing
genotype contributes beta x (mean effect-allele count of that variant among the scored target samples).
Then fit by OLS `y ~ 1 + age + sex + PC1..PC4` (base) and the same plus `score` (full) and report the
ordinary (unadjusted) R^2 of both and their difference."""


def prs_spec(used_ids, sample_list, scores, n, nv, r2b, r2f):
    num = {"rtol": 1e-6, "atol": 1e-6}
    return [{"type": "set", "file": "used_variants.txt", "expected": used_ids},
            {"type": "rows", "file": "scores.tsv", "id_col": "IID", "exact_ids": True, "cols": {"score": num},
             "expected": {s: {"score": float(v)} for s, v in zip(sample_list, scores)}},
            {"type": "json", "file": "r2.json", "fields": {
                "n": (n, {"kind": "int"}), "n_variants": (nv, {"kind": "int"}),
                "r2_base": (r2b, {"rtol": 1e-5, "atol": 1e-6}), "r2_full": (r2f, {"rtol": 1e-5, "atol": 1e-6}),
                "delta_r2": (r2f - r2b, {"rtol": 1e-4, "atol": 1e-6})}}]


def r2_pair(y, C, s):
    X0 = np.column_stack([np.ones(len(y)), C])
    return R.r2(y, X0), R.r2(y, np.column_stack([X0, s]))


def task_prs_a():
    rng, variants, G, widx, est_b, y, age, sex, pcs = prs_world(707)
    ids = sample_ids(G.shape[1], "T")
    present = rng.random(len(widx)) > 0.08
    eff_ref = rng.random(len(widx)) < 0.35
    wrows, used, signs, betas, rows_g = [], [], [], [], []
    for k, i in enumerate(widx):
        v = variants[i]
        ea, oa = (v["ref"], v["alt"]) if eff_ref[k] else (v["alt"], v["ref"])
        wrows.append([v["id"], ea, oa, est_b[k]])
        if present[k]:
            used.append(v["id"]); signs.append(-1 if eff_ref[k] else 1); betas.append(est_b[k]); rows_g.append(i)
    tv = [variants[i] for i in range(len(variants)) if i not in set(widx[~present])]
    tG = G[[i for i in range(len(variants)) if i not in set(widx[~present])]]
    s = R.score(G[rows_g], signs, betas)
    C = np.column_stack([age, sex, pcs])
    r2b, r2f = r2_pair(y, C, s)
    write_task(
        "statgen-prs-a", difficulty="medium", tags=["prs", "polygenic-score", "allele-harmonization"],
        instruction=f"""
        Score a held-out target cohort with fixed GWAS weights and measure the gain in R^2.
        `/app/data/weights.tsv` (columns `variant_id`, `effect_allele`, `other_allele`, `beta`; IDs are
        rsIDs) holds the weights. `/app/data/target.vcf.gz` has target genotypes and
        `/app/data/target_pheno.tsv` has `IID`, `y`, `age`, `sex`, `PC1`-`PC4`.

        Use weight variants present in the target with the same two alleles; the effect allele may be
        either the VCF's REF or ALT allele. Score all target samples. {PRS_RULES}

        {PRS_OUT}
        """,
        data={"weights.tsv": lambda p: write_rows(p, ["variant_id", "effect_allele", "other_allele", "beta"], wrows),
              "target.vcf.gz": lambda p: write_vcf(p, ids, tv, tG),
              "target_pheno.tsv": lambda p: write_rows(p, ["IID", "y", "age", "sex", "PC1", "PC2", "PC3", "PC4"],
                                                        [[i, y[k], int(age[k]), int(sex[k]), *pcs[k]] for k, i in enumerate(ids)])},
        solve_main=_SOLVE_PRS.format(match="sg = R.harmonize(w['effect_allele'], w['other_allele'], v['ref'], v['alt'])",
                                     key="v['id']", sample_filter="True", pheno="target_pheno.tsv"),
        wrong_main={"effect allele assumed to be ALT": _SOLVE_PRS.format(
            match="sg = 1 if {w['effect_allele'], w['other_allele']} == {v['ref'], v['alt']} else None",
            key="v['id']", sample_filter="True", pheno="target_pheno.tsv")},
        spec=prs_spec(used, ids, s, len(ids), len(used), r2b, r2f))


_SOLVE_PRS = """
ids, vs, G = R.read_vcf(f"{{DATA}}/target.vcf.gz")
W = R.read_table(f"{{DATA}}/weights.tsv")
by_key = {{}}
for i, v in enumerate(vs):
    by_key.setdefault({key}, i)
used, signs, betas, rows = [], [], [], []
for w in W:
    k = w["variant_id"]
    if k not in by_key:
        continue
    i = by_key[k]; v = vs[i]
    if v["multiallelic"]:
        continue
    {match}
    if sg is None:
        continue
    used.append(k); signs.append(sg); betas.append(float(w["beta"])); rows.append(i)
ph = {{r["IID"]: r for r in R.read_table(f"{{DATA}}/{pheno}")}}
keep = [j for j, s in enumerate(ids) if ({sample_filter})]
sc = R.score(G[rows][:, keep], signs, betas)
sids = [ids[j] for j in keep]
fit = [t for t, s in enumerate(sids) if s in ph and ph[s]["y"].strip() not in ("-9", "NA", "")]
y = np.array([float(ph[sids[t]]["y"]) for t in fit])
C = np.array([[float(ph[sids[t]][c]) for c in ["age", "sex", "PC1", "PC2", "PC3", "PC4"]] for t in fit])
X0 = np.column_stack([np.ones(len(y)), C])
r2b = R.r2(y, X0); r2f = R.r2(y, np.column_stack([X0, sc[fit]]))
open(f"{{OUT}}/used_variants.txt", "w").write("\\n".join(used) + "\\n")
R.write_tsv(f"{{OUT}}/scores.tsv", ["IID", "score"], [[s, x] for s, x in zip(sids, sc)])
json.dump({{"n": len(y), "n_variants": len(used), "r2_base": r2b, "r2_full": r2f, "delta_r2": r2f - r2b}},
          open(f"{{OUT}}/r2.json", "w"), indent=1)
"""


def task_prs_b():
    rng, variants, G, widx, est_b, y, age, sex, pcs = prs_world(808)
    ids = sample_ids(G.shape[1], "T")
    eff_ref = rng.random(len(widx)) < 0.35
    strand = rng.random(len(widx)) < 0.15
    bad = rng.random(len(widx)) < 0.03
    wrows, used, signs, betas, rows_g = [], [], [], [], []
    for k, i in enumerate(widx):
        v = variants[i]
        ea, oa = (v["ref"], v["alt"]) if eff_ref[k] else (v["alt"], v["ref"])
        if strand[k]:
            ea, oa = R.COMPLEMENT[ea], R.COMPLEMENT[oa]
        if bad[k]:
            oa = next(b for b in "ACGT" if b not in (ea, oa, R.COMPLEMENT[ea]))
        wrows.append([f"22:{v['pos']}", ea, oa, est_b[k]])
        sg = R.harmonize(ea, oa, v["ref"], v["alt"], drop_palindromic=True, allow_strand_flip=True)
        if sg is not None:
            used.append(f"22:{v['pos']}"); signs.append(sg); betas.append(est_b[k]); rows_g.append(i)
    s = R.score(G[rows_g], signs, betas)
    r2b, r2f = r2_pair(y, np.column_stack([age, sex, pcs]), s)
    n_pal = sum({variants[i]["ref"], variants[i]["alt"]} in ({"A", "T"}, {"C", "G"}) for i in widx)
    assert n_pal > 20, n_pal
    write_task(
        "statgen-prs-b", difficulty="hard", tags=["prs", "strand-flip", "palindromic", "allele-harmonization"],
        instruction=f"""
        Score a held-out target cohort with fixed GWAS weights and measure the gain in R^2.
        `/app/data/weights.tsv` (columns `variant_id` as CHROM:POS, `effect_allele`, `other_allele`,
        `beta`) holds the weights; their alleles may be reported on either strand.
        `/app/data/target.vcf.gz` (variant IDs are rsIDs) has target genotypes and
        `/app/data/target_pheno.tsv` has `IID`, `y`, `age`, `sex`, `PC1`-`PC4`.

        Harmonize each weight to the target by position: drop strand-ambiguous (palindromic A/T or C/G)
        variants; otherwise accept a direct match, a REF/ALT swap, or either of those after
        complementing both weight alleles; drop anything else. Score all target samples. {PRS_RULES}

        {PRS_OUT}
        """,
        data={"weights.tsv": lambda p: write_rows(p, ["variant_id", "effect_allele", "other_allele", "beta"], wrows),
              "target.vcf.gz": lambda p: write_vcf(p, ids, variants, G),
              "target_pheno.tsv": lambda p: write_rows(p, ["IID", "y", "age", "sex", "PC1", "PC2", "PC3", "PC4"],
                                                        [[i, y[k], int(age[k]), int(sex[k]), *pcs[k]] for k, i in enumerate(ids)])},
        solve_main=_SOLVE_PRS.format(
            match="sg = R.harmonize(w['effect_allele'], w['other_allele'], v['ref'], v['alt'], True, True)",
            key="f\"{v['chrom']}:{v['pos']}\"", sample_filter="True", pheno="target_pheno.tsv"),
        wrong_main={"palindromic SNPs kept": _SOLVE_PRS.format(
            match="sg = R.harmonize(w['effect_allele'], w['other_allele'], v['ref'], v['alt'], False, True)",
            key="f\"{v['chrom']}:{v['pos']}\"", sample_filter="True", pheno="target_pheno.tsv"),
                    "no strand-flip handling": _SOLVE_PRS.format(
            match="sg = R.harmonize(w['effect_allele'], w['other_allele'], v['ref'], v['alt'], True, False)",
            key="f\"{v['chrom']}:{v['pos']}\"", sample_filter="True", pheno="target_pheno.tsv")},
        spec=prs_spec(used, ids, s, len(ids), len(used), r2b, r2f))


def task_prs_c():
    rng, variants, G, widx, est_b, y, age, sex, pcs = prs_world(909, n_target=560)
    ids = sample_ids(G.shape[1], "T")
    disc = sorted(rng.choice(len(ids), 60, replace=False))
    disc_ids = [ids[k] for k in disc] + [f"D{j:04d}" for j in range(1, 941)]
    held = [k for k in range(len(ids)) if k not in set(disc)]
    eff_ref = rng.random(len(widx)) < 0.35
    multi = set(rng.choice(len(widx), 6, replace=False))
    wrows, used, signs, betas, rows_g = [], [], [], [], []
    tv = [dict(v) for v in variants]
    for k, i in enumerate(widx):
        v = tv[i]
        ea, oa = (v["ref"], v["alt"]) if eff_ref[k] else (v["alt"], v["ref"])
        wrows.append([v["id"], ea, oa, est_b[k]])
        if k in multi:
            v["alt"] = v["alt"] + "," + next(b for b in "ACGT" if b not in (v["ref"], v["alt"]))
            v["multiallelic"] = True
            continue
        used.append(v["id"]); signs.append(-1 if eff_ref[k] else 1); betas.append(est_b[k]); rows_g.append(i)
    s = R.score(G[rows_g][:, held], signs, betas)
    miss_y = set(rng.choice(held, 25, replace=False))
    fit = [t for t, k in enumerate(held) if k not in miss_y]
    C = np.column_stack([age, sex, pcs])[held]
    r2b, r2f = r2_pair(y[held][fit], C[fit], s[fit])
    prow = []
    for k in rng.permutation(len(ids)):
        prow.append([ids[k], "-9" if k in miss_y else y[k], int(age[k]), int(sex[k]), *pcs[k]])
    write_task(
        "statgen-prs-c", difficulty="hard", tags=["prs", "sample-overlap", "allele-harmonization", "held-out"],
        instruction=f"""
        Score a held-out target cohort with fixed GWAS weights and measure the gain in R^2.
        `/app/data/weights.tsv` (`variant_id` rsID, `effect_allele`, `other_allele`, `beta`) holds the
        weights. `/app/data/target.vcf.gz` has target genotypes; `/app/data/target_pheno.tsv` has `IID`,
        `y` (missing = -9), `age`, `sex`, `PC1`-`PC4` in a different sample order.
        `/app/data/discovery_samples.txt` lists the samples used to estimate the weights.

        Remove every target sample that was in the discovery GWAS; score all remaining target samples.
        Use weight variants present in the target as biallelic records with the same two alleles (the
        effect allele may be REF or ALT); skip multi-allelic records. {PRS_RULES}
        Fit the R^2 models on scored samples with a non-missing `y`.

        {PRS_OUT}
        """,
        data={"weights.tsv": lambda p: write_rows(p, ["variant_id", "effect_allele", "other_allele", "beta"], wrows),
              "target.vcf.gz": lambda p: write_vcf(p, ids, tv, G),
              "target_pheno.tsv": lambda p: write_rows(p, ["IID", "y", "age", "sex", "PC1", "PC2", "PC3", "PC4"], prow),
              "discovery_samples.txt": lambda p: open(p, "w").write("\n".join(sorted(disc_ids)) + "\n")},
        solve_main="disc = set(l.strip() for l in open(f\"{DATA}/discovery_samples.txt\") if l.strip())\n" +
        _SOLVE_PRS.format(match="sg = R.harmonize(w['effect_allele'], w['other_allele'], v['ref'], v['alt'])",
                          key="v['id']", sample_filter="s not in disc", pheno="target_pheno.tsv"),
        wrong_main={"discovery samples not removed": "disc = set()\n" +
                    _SOLVE_PRS.format(match="sg = R.harmonize(w['effect_allele'], w['other_allele'], v['ref'], v['alt'])",
                                      key="v['id']", sample_filter="s not in disc", pheno="target_pheno.tsv")},
        spec=prs_spec(used, [ids[k] for k in held], s, len(fit), len(used), r2b, r2f))


# --------------------------------------------------------------------------------- pipeline
def task_pipeline():
    rng = np.random.default_rng(1010)
    m, n_d, n_t = 2000, 900, 400
    variants = make_variants(rng, m, span=40_000_000)
    freqs = rng.uniform(0.1, 0.9, size=m)
    Gd = rng.binomial(2, np.tile(freqs[:, None], (1, n_d))).astype(float)
    Gt = rng.binomial(2, np.tile(freqs[:, None], (1, n_t))).astype(float)
    causal = rng.choice(np.arange(20, m - 20), 8, replace=False)
    eff = rng.choice([-1, 1], 8) * rng.uniform(0.2, 0.35, 8)
    for c in causal:  # nearby proxies in LD with the causal variant (within 60 kb)
        for off in (1, 2, -1):
            j = c + off
            src = Gd[c].copy(); flip = rng.random(n_d) < 0.08
            src[flip] = rng.binomial(2, freqs[j], int(flip.sum()))
            Gd[j] = src
            srt = Gt[c].copy(); flip = rng.random(n_t) < 0.08
            srt[flip] = rng.binomial(2, freqs[j], int(flip.sum()))
            Gt[j] = srt
            variants[j]["pos"] = variants[c]["pos"] + off * 20_000
    order = np.argsort([v["pos"] for v in variants])
    variants = [variants[i] for i in order]
    Gd, Gt = Gd[order], Gt[order]
    causal = np.array([int(np.where(order == c)[0][0]) for c in causal])

    def pheno(G, n):
        age = rng.integers(40, 75, size=n).astype(float)
        sex = rng.integers(0, 2, size=n).astype(float)
        y = (eff[:, None] * G[causal]).sum(axis=0) + 0.02 * age + 0.3 * sex + rng.normal(0, 1, n)
        return y, age, sex

    yd, ad, sd = pheno(Gd, n_d)
    yt, at, st = pheno(Gt, n_t)
    Gd, Gt = add_missing(rng, Gd, 0.005), add_missing(rng, Gt, 0.005)
    d_ids, t_ids = sample_ids(n_d, "D"), sample_ids(n_t, "T")
    res = R.gwas(Gd, yd, np.column_stack([ad, sd]))
    sel = clump(variants, res)
    s = R.score(Gt[sel], [1] * len(sel), [res[i]["beta"] for i in sel])
    r2b, r2f = r2_pair(yt, np.column_stack([at, st]), s)
    num = {"rtol": 1e-4, "atol": 1e-7}
    write_task(
        "statgen-gwas-prs-pipeline", difficulty="hard", tags=["gwas", "clumping", "prs", "pipeline"],
        instruction="""
        Build a polygenic score end to end. Discovery: `/app/data/discovery.vcf.gz` and
        `/app/data/discovery_pheno.tsv` (`IID`, `y`, `age`, `sex`). Target: `/app/data/target.vcf.gz`
        and `/app/data/target_pheno.tsv` (same columns).

        1. Discovery GWAS: for each variant OLS `y ~ 1 + dosage + age + sex` (dosage = ALT count; samples
           missing a genotype are left out for that variant); two-sided t-test p-value.
        2. Select variants with p < 1e-5, then clump by distance: go through them from the smallest p
           upward and keep a variant unless it lies within 250,000 bp of an already kept variant.
        3. Score target samples: sum of discovery beta x ALT dosage over kept variants; a missing
           genotype contributes beta x the mean ALT dosage of that variant in the target.
        4. In the target, fit OLS `y ~ 1 + age + sex` (base) and the same plus the score (full).

        Write `/app/output/clumped.tsv` (header `variant_id	beta	p`, the kept variants) and
        `/app/output/r2.json` with keys `n_variants`, `r2_base`, `r2_full`, `delta_r2`.
        """,
        data={"discovery.vcf.gz": lambda p: write_vcf(p, d_ids, variants, Gd),
              "discovery_pheno.tsv": lambda p: write_rows(p, ["IID", "y", "age", "sex"],
                                                           [[i, yd[k], int(ad[k]), int(sd[k])] for k, i in enumerate(d_ids)]),
              "target.vcf.gz": lambda p: write_vcf(p, t_ids, variants, Gt),
              "target_pheno.tsv": lambda p: write_rows(p, ["IID", "y", "age", "sex"],
                                                        [[i, yt[k], int(at[k]), int(st[k])] for k, i in enumerate(t_ids)])},
        solve_main=_SOLVE_PIPE.replace("CLUMP_KB", "250000"),
        wrong_main={"no clumping (all p < 1e-5)": _SOLVE_PIPE.replace("CLUMP_KB", "0")},
        spec=[{"type": "rows", "file": "clumped.tsv", "id_col": "variant_id", "exact_ids": True,
               "cols": {"beta": num, "p": {"kind": "log10p", "atol": 0.01}},
               "expected": {variants[i]["id"]: {"beta": res[i]["beta"], "p": res[i]["p"]} for i in sel}},
              {"type": "json", "file": "r2.json", "fields": {
                  "n_variants": (len(sel), {"kind": "int"}), "r2_base": (r2b, {"rtol": 1e-5, "atol": 1e-6}),
                  "r2_full": (r2f, {"rtol": 1e-5, "atol": 1e-6}), "delta_r2": (r2f - r2b, {"rtol": 1e-4, "atol": 1e-6})}}])


def clump(variants, res, pmax=1e-5, kb=250_000):
    cand = sorted([i for i, r in enumerate(res) if r["p"] < pmax], key=lambda i: res[i]["p"])
    kept = []
    for i in cand:
        if all(abs(variants[i]["pos"] - variants[j]["pos"]) > kb for j in kept):
            kept.append(i)
    return kept


_SOLVE_PIPE = """
d_ids, vs, Gd = R.read_vcf(f"{DATA}/discovery.vcf.gz")
t_ids, vt, Gt = R.read_vcf(f"{DATA}/target.vcf.gz")
dp = {r["IID"]: r for r in R.read_table(f"{DATA}/discovery_pheno.tsv")}
tp = {r["IID"]: r for r in R.read_table(f"{DATA}/target_pheno.tsv")}
yd = np.array([float(dp[i]["y"]) for i in d_ids]); Cd = np.array([[float(dp[i]["age"]), float(dp[i]["sex"])] for i in d_ids])
res = R.gwas(Gd, yd, Cd)
cand = sorted([i for i, r in enumerate(res) if r["p"] < 1e-5], key=lambda i: res[i]["p"])
kept = []
for i in cand:
    if all(abs(vs[i]["pos"] - vs[j]["pos"]) > CLUMP_KB for j in kept):
        kept.append(i)
sc = R.score(Gt[kept], [1] * len(kept), [res[i]["beta"] for i in kept])
yt = np.array([float(tp[i]["y"]) for i in t_ids]); Ct = np.array([[float(tp[i]["age"]), float(tp[i]["sex"])] for i in t_ids])
X0 = np.column_stack([np.ones(len(yt)), Ct])
r2b = R.r2(yt, X0); r2f = R.r2(yt, np.column_stack([X0, sc]))
R.write_tsv(f"{OUT}/clumped.tsv", ["variant_id", "beta", "p"], [[vs[i]["id"], res[i]["beta"], res[i]["p"]] for i in kept])
json.dump({"n_variants": len(kept), "r2_base": r2b, "r2_full": r2f, "delta_r2": r2f - r2b}, open(f"{OUT}/r2.json", "w"), indent=1)
"""

ALL = {"statgen-qc-pca-a": task_qc_a, "statgen-qc-pca-b": task_qc_b, "statgen-qc-pca-c": task_qc_c,
       "statgen-gwas-a": task_gwas_a, "statgen-gwas-b": task_gwas_b, "statgen-gwas-c": task_gwas_c,
       "statgen-prs-a": task_prs_a, "statgen-prs-b": task_prs_b, "statgen-prs-c": task_prs_c,
       "statgen-gwas-prs-pipeline": task_pipeline}

if __name__ == "__main__":
    for name in (sys.argv[1:] or ALL):
        print(f"== {name}")
        ALL[name]()
