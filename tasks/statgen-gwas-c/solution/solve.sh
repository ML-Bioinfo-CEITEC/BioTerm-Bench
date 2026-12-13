#!/usr/bin/env bash
# Oracle: reference implementation (scripts/statgen/reflib.py) + task code.
set -euo pipefail
mkdir -p /app/output
cat > /tmp/reflib.py <<'REFLIB'
"""Reference implementations for the statistical-genetics tasks (BioTerm-Bench v1.1 candidates).

This file is embedded verbatim into every task's solution/solve.sh and is also imported
by the generator to compute the answer keys, so the oracle and the gold always agree.
Only numpy / scipy / the standard library are used (all present in bioterm-base:v1).
"""
from __future__ import annotations

import csv
import gzip
import math

import numpy as np
from scipy import stats

COMPLEMENT = {"A": "T", "T": "A", "C": "G", "G": "C"}


# ----------------------------------------------------------------------------- I/O
def read_vcf(path):
    """Return (sample_ids, variants, G) with G[variant, sample] = ALT dosage (nan = missing).

    variants: list of dicts {chrom, pos, id, ref, alt}. Multi-allelic records (ALT with a
    comma) are kept in `variants` with key 'multiallelic': True and an all-nan row.
    """
    opener = gzip.open if str(path).endswith(".gz") else open
    samples, variants, rows = None, [], []
    with opener(path, "rt") as fh:
        for line in fh:
            if line.startswith("##"):
                continue
            f = line.rstrip("\n").split("\t")
            if line.startswith("#CHROM"):
                samples = f[9:]
                continue
            v = {"chrom": f[0], "pos": int(f[1]), "id": f[2], "ref": f[3], "alt": f[4],
                 "multiallelic": "," in f[4]}
            gt_idx = f[8].split(":").index("GT")
            dos = np.full(len(samples), np.nan)
            if not v["multiallelic"]:
                for j, cell in enumerate(f[9:]):
                    gt = cell.split(":")[gt_idx].replace("|", "/")
                    if gt in ("0/0",):
                        dos[j] = 0
                    elif gt in ("0/1", "1/0"):
                        dos[j] = 1
                    elif gt == "1/1":
                        dos[j] = 2
            variants.append(v)
            rows.append(dos)
    return samples, variants, np.array(rows)


def read_table(path, delim=None):
    with open(path) as fh:
        text = fh.read()
    if delim is None:
        delim = "," if text.split("\n", 1)[0].count(",") > text.split("\n", 1)[0].count("\t") else "\t"
    return list(csv.DictReader(text.splitlines(), delimiter=delim))


def write_tsv(path, header, rows):
    with open(path, "w") as fh:
        fh.write("\t".join(header) + "\n")
        for r in rows:
            fh.write("\t".join(fmt(x) for x in r) + "\n")


def fmt(x):
    if isinstance(x, (float, np.floating)):
        return f"{float(x):.10g}"
    return str(x)


# ----------------------------------------------------------------------------- QC
def sample_call_rate(G):
    return 1.0 - np.isnan(G).mean(axis=0)


def variant_stats(G):
    """Per variant: call rate, ALT allele frequency, HWE chi-square p (1 df, no correction)."""
    called = ~np.isnan(G)
    n = called.sum(axis=1)
    call = n / G.shape[1]
    with np.errstate(invalid="ignore", divide="ignore"):
        alt = np.nansum(G, axis=1) / (2 * n)
    n0 = np.sum(G == 0, axis=1)
    n1 = np.sum(G == 1, axis=1)
    n2 = np.sum(G == 2, axis=1)
    hwe_p = np.ones(G.shape[0])
    for i in range(G.shape[0]):
        if n[i] == 0:
            continue
        p = alt[i]
        exp = np.array([(1 - p) ** 2, 2 * p * (1 - p), p ** 2]) * n[i]
        obs = np.array([n0[i], n1[i], n2[i]])
        if np.any(exp == 0):
            continue
        chi = float(np.sum((obs - exp) ** 2 / exp))
        hwe_p[i] = float(stats.chi2.sf(chi, 1))
    return call, alt, hwe_p


def qc_filter(G, sample_min_call=0.95, var_min_call=0.98, min_maf=0.05, min_hwe_p=1e-6):
    """Sample filter first (on all variants), then variant filters computed on kept samples."""
    keep_s = sample_call_rate(G) >= sample_min_call
    call, alt, hwe = variant_stats(G[:, keep_s])
    maf = np.minimum(alt, 1 - alt)
    keep_v = (call >= var_min_call) & (maf >= min_maf) & (hwe >= min_hwe_p)
    return keep_s, keep_v


def standardize(G, p=None):
    """(g - 2p) / sqrt(2p(1-p)); missing -> 0 (mean imputation). p = ALT freq (default: from G)."""
    if p is None:
        n = (~np.isnan(G)).sum(axis=1)
        p = np.nansum(G, axis=1) / (2 * n)
    X = (G - 2 * p[:, None]) / np.sqrt(2 * p * (1 - p))[:, None]
    X[np.isnan(X)] = 0.0
    return X, p


def pca_scores(G, k):
    """Sample PC scores (samples x k) = U_k * S_k of the standardized (variants x samples) matrix."""
    X, p = standardize(G)
    U, S, Vt = np.linalg.svd(X.T, full_matrices=False)
    return U[:, :k] * S[:k], Vt[:k].T, p, S


def kinship(G):
    """phi_ij = (X^T X)_ij / (2 M) with X standardized (variants x samples)."""
    X, _ = standardize(G)
    return X.T @ X / (2 * X.shape[0])


# ----------------------------------------------------------------------------- regression
def ols(y, X):
    """OLS with intercept already in X. Returns beta, se, p (two-sided t), dof."""
    XtX = X.T @ X
    beta = np.linalg.solve(XtX, X.T @ y)
    resid = y - X @ beta
    dof = X.shape[0] - X.shape[1]
    sigma2 = float(resid @ resid) / dof
    se = np.sqrt(np.diag(sigma2 * np.linalg.inv(XtX)))
    t = beta / se
    p = 2 * stats.t.sf(np.abs(t), dof)
    return beta, se, p, dof


def r2(y, X):
    beta = np.linalg.lstsq(X, y, rcond=None)[0]
    resid = y - X @ beta
    return 1.0 - float(resid @ resid) / float(((y - y.mean()) ** 2).sum())


def gwas(G, y, C):
    """Per-variant OLS y ~ 1 + g + C on samples with non-missing genotype. Returns list of dicts."""
    out = []
    for i in range(G.shape[0]):
        g = G[i]
        m = ~np.isnan(g)
        X = np.column_stack([np.ones(m.sum()), g[m], C[m]])
        beta, se, p, _ = ols(y[m], X)
        out.append({"n": int(m.sum()), "beta": float(beta[1]), "se": float(se[1]), "p": float(p[1]),
                    "alt_freq": float(g[m].sum() / (2 * m.sum()))})
    return out


def inverse_normal(y):
    """Rank-based inverse normal transform, Blom offset: Phi^-1((r - 3/8) / (n + 1/4)), ties averaged."""
    r = stats.rankdata(y, method="average")
    return stats.norm.ppf((r - 0.375) / (len(y) + 0.25))


# ----------------------------------------------------------------------------- PRS
def harmonize(w_ea, w_oa, v_ref, v_alt, drop_palindromic=False, allow_strand_flip=False):
    """Return +1 (effect allele = ALT), -1 (effect allele = REF) or None (unusable)."""
    pair = {w_ea, w_oa}
    if drop_palindromic and pair in ({"A", "T"}, {"C", "G"}):
        return None
    if (w_ea, w_oa) == (v_alt, v_ref):
        return 1
    if (w_ea, w_oa) == (v_ref, v_alt):
        return -1
    if allow_strand_flip and w_ea in COMPLEMENT and w_oa in COMPLEMENT:
        ce, co = COMPLEMENT[w_ea], COMPLEMENT[w_oa]
        if (ce, co) == (v_alt, v_ref):
            return 1
        if (ce, co) == (v_ref, v_alt):
            return -1
    return None


def score(G_used, signs, betas):
    """PRS = sum beta * effect-allele dosage; missing -> 2 * effect-allele frequency in the target."""
    total = np.zeros(G_used.shape[1])
    for i in range(G_used.shape[0]):
        g = G_used[i].copy()
        if signs[i] < 0:
            g = 2 - g
        mean = np.nanmean(g)
        g[np.isnan(g)] = mean
        total += betas[i] * g
    return total
REFLIB
python3 - <<'PY'
import sys; sys.path.insert(0, '/tmp')
import json, os
import numpy as np
import reflib as R
DATA = os.environ.get("BT_DATA", "/app/data")
OUT = os.environ.get("BT_OUT", "/app/output")
os.makedirs(OUT, exist_ok=True)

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

res = R.gwas(Gk, R.inverse_normal(y), C)
for r in res:
    r["eaf"] = 1 - r["alt_freq"] if r["alt_freq"] > 0.5 else r["alt_freq"]
    if r["alt_freq"] > 0.5:
        r["beta"] = -r["beta"]
EA = lambda i: vs[i]["ref"] if res[i]["alt_freq"] > 0.5 else vs[i]["alt"]
EXTRA_H = ["eaf"]; EXTRA = lambda i: [res[i]["eaf"]]

lead = int(np.argmin([r["p"] for r in res]))
R.write_tsv(f"{OUT}/gwas.tsv", ["variant_id", "effect_allele", "n", "beta", "se", "p"] + EXTRA_H,
            [[v["id"], EA(i), r["n"], r["beta"], r["se"], r["p"]] + EXTRA(i) for i, (v, r) in enumerate(zip(vs, res))])
json.dump({"variant_id": vs[lead]["id"], "effect_allele": EA(lead), "n": res[lead]["n"], "beta": res[lead]["beta"],
           "se": res[lead]["se"], "p": res[lead]["p"]}, open(f"{OUT}/lead.json", "w"), indent=1)

PY
