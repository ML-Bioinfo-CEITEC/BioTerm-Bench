#!/usr/bin/env python3
"""BioTerm v1.1 first analysis: figure of pass rate vs release date, regression on date + size, 2PL IRT.

Run after build_matrix.py:
    uv run --with numpy,scipy,pandas,matplotlib,statsmodels python scripts/analysis/analyze.py [--include-experimental]

Inputs:  analysis/models.csv, analysis/model_summary.csv, analysis/counts_long.csv
Outputs: analysis/figures/fig1_passrate_vs_date.{png,pdf}, fig2_irt_ability_vs_date.{png,pdf},
         fig3_irt_items.{png,pdf}; analysis/irt_items.csv, analysis/irt_models.csv, analysis/stats_summary.md

Model set: status == "included" (and "experimental" with --include-experimental). Budget-stopped, replaced-route
and laptop runs are excluded from the statistics (laptop Inkling is compared separately in the README).
"""
import argparse
import math
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.dates  # noqa: E402,F401
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy import optimize, special  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
A = os.path.join(ROOT, "analysis")
FIG = os.path.join(A, "figures")
NEW = ["statgen-prs-b", "statgen-gwas-c", "statgen-qc-pca-c"]
# dataviz reference palette, validated (light): blue / orange / aqua + marker shape as secondary encoding
SIZE_STYLE = {"small": ("#257de0", "o", "≤15B"), "medium": ("#f47230", "s", "15–40B"),
              "large": ("#00b894", "^", ">40B / undisclosed (reference)")}
TXT, TXT2 = "#191919", "#666666"


def load(include_exp):
    ms = pd.read_csv(os.path.join(A, "models.csv"))
    ss = pd.read_csv(os.path.join(A, "model_summary.csv"))
    cl = pd.read_csv(os.path.join(A, "counts_long.csv"))
    keep = {"included"} | ({"experimental"} if include_exp else set())
    ms = ms[ms.status.isin(keep)].copy()
    ms["date"] = pd.to_datetime(ms.release_date, errors="coerce")
    ss = ss.merge(ms[["model_id", "date", "vendor", "params_active_b"]], on="model_id")
    ss = ss[ss.attempts > 0]
    cl = cl[cl.model_id.isin(ss.model_id)]
    return ms, ss, cl


def style_axes(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#bbbbbb")
    ax.tick_params(colors=TXT2, labelsize=8)
    ax.grid(axis="y", color="#eeeeee", linewidth=0.8)
    ax.set_axisbelow(True)


def fig_vs_date(df, ycol, lo, hi, ylabel, fname, title):
    os.makedirs(FIG, exist_ok=True)
    d = df.dropna(subset=["date"]).sort_values("date")
    fig, ax = plt.subplots(figsize=(10, 5.6), dpi=150)
    style_axes(ax)
    for cls, (col, mk, lab) in SIZE_STYLE.items():
        s = d[d.size_class == cls]
        if s.empty:
            continue
        x = s.date.values
        if lo is not None:
            ax.vlines(x, s[lo], s[hi], color=col, alpha=0.35, linewidth=1.5)
        ax.scatter(x, s[ycol], s=46, marker=mk, color=col, edgecolor="white", linewidth=1.5, zorder=3,
                   label=f"{lab} (n={len(s)})")
    # greedy label placement: push a label down/up in 7-pt steps until it clears earlier labels nearby
    fig.canvas.draw()
    tr = ax.transData
    placed = []
    for _, r in d.sort_values(ycol, ascending=False).iterrows():
        px, py = tr.transform((matplotlib.dates.date2num(r.date), r[ycol]))
        w = 3.2 * len(r.display_name) + 6
        for k in [0, -1, 1, -2, 2, -3, 3, -4, 4, -5, 5, -6, 6]:
            oy = 2 + 7 * k
            box = (px + 4, py + oy, px + 4 + w, py + oy + 7)
            if all(box[2] < b[0] or box[0] > b[2] or box[3] < b[1] or box[1] > b[3] for b in placed):
                break
        placed.append(box)
        ax.annotate(r.display_name, (r.date, r[ycol]), xytext=(4, oy), textcoords="offset points",
                    fontsize=5.5, color=TXT2, arrowprops=dict(arrowstyle="-", color="#cccccc", lw=0.5) if k else None)
    ax.set_ylabel(ylabel, fontsize=9, color=TXT)
    ax.set_xlabel("Release date (proxy: first listing on OpenRouter / Hugging Face)", fontsize=9, color=TXT)
    ax.set_title(title, fontsize=11, color=TXT, loc="left")
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(os.path.join(FIG, f"{fname}.{ext}"))
    plt.close(fig)


# ---------------------------------------------------------------- regression on date + size
def regressions(ss, cl, ms):
    import statsmodels.api as sm
    from statsmodels.genmod.bayes_mixed_glm import BinomialBayesMixedGLM
    out = []
    t0 = pd.Timestamp("2024-07-01")
    m = ss.dropna(subset=["date"]).copy()
    m["years"] = (m.date - t0).dt.days / 365.25
    m["known_size"] = pd.to_numeric(m.params_total_b, errors="coerce")
    mk = m.dropna(subset=["known_size"]).copy()
    mk["log2_params"] = np.log2(mk.known_size)
    mk["log2_active"] = np.log2(pd.to_numeric(mk.params_active_b, errors="coerce"))
    k = (mk.pass_rate * mk.attempts).round()
    mk["elogit"] = np.log((k + 0.5) / (mk.attempts - k + 0.5))  # empirical logit per model
    out.append(f"Models with known size and date: {len(mk)} (of {len(m)} included; models without a date or size are left out).\n")
    out.append(f"Spearman correlation of years and log2(total params) across these models: "
               f"{mk[['years', 'log2_params']].corr(method='spearman').iloc[0, 1]:.2f}\n")
    for cols, name in [(["years"], "date only"), (["log2_params"], "size only"), (["years", "log2_params"], "date + size"),
                       (["years", "log2_active"], "date + active size")]:
        sub = mk.dropna(subset=cols)  # active size is missing for a few MoE models
        X = sm.add_constant(sub[cols])
        r = sm.OLS(sub.elogit, X).fit(cov_type="HC3")  # one observation per model: honest n, robust SEs
        out.append(f"\n### Model-level OLS on empirical logit of pass rate (n = {len(sub)} models, HC3 SEs): ~ {' + '.join(cols)}  [{name}]\n")
        out.append(f"R^2={r.rsquared:.2f}\n\n| term | coef (logit) | SE | p |\n|---|---|---|---|\n")
        for t in r.params.index:
            out.append(f"| {t} | {r.params[t]:.3f} | {r.bse[t]:.3f} | {r.pvalues[t]:.2g} |\n")
    # task-level Bayesian GLMM: one row per (model, task) binomial -> expand to Bernoulli rows
    d = cl.merge(mk[["model_id", "years", "log2_params"]], on="model_id")
    rows = []
    for _, r in d.iterrows():
        rows += [(r.model_id, r.task, r.years, r.log2_params, 1)] * int(r.passes)
        rows += [(r.model_id, r.task, r.years, r.log2_params, 0)] * int(r.attempts - r.passes)
    b = pd.DataFrame(rows, columns=["model_id", "task", "years", "log2_params", "y"])
    b["years_c"] = b.years - b.years.mean()
    b["size_c"] = b.log2_params - b.log2_params.mean()
    vc = {"task": "0 + C(task)", "model": "0 + C(model_id)"}
    g = BinomialBayesMixedGLM.from_formula("y ~ years_c + size_c", vc, b).fit_vb()
    out.append(f"\n### Trial-level Bayesian binomial GLMM (variational Bayes): y ~ years + log2(params) + (1|task) + (1|model)\n")
    out.append(f"N trials = {len(b)}, models = {b.model_id.nunique()}, tasks = {b.task.nunique()}\n\n")
    out.append("| term | posterior mean | posterior SD |\n|---|---|---|\n")
    for i, nm in enumerate(g.model.exog_names):
        out.append(f"| {nm} | {g.fe_mean[i]:.3f} | {g.fe_sd[i]:.3f} |\n")
    for i, nm in enumerate(g.model.vcp_names):
        out.append(f"| SD of random effect: {nm} | {math.exp(g.vcp_mean[i]):.3f} | (log-SD sd {g.vcp_sd[i]:.3f}) |\n")
    out.append("\nInterpretation: `years_c` is the change in log-odds of passing a task per year of release date at fixed "
               "size; `size_c` the change per doubling of total parameters at fixed date.\n")
    return "".join(out)


# ---------------------------------------------------------------- 2PL IRT, binomial, marginal ML
def irt_2pl(cl):
    models = sorted(cl.model_id.unique())
    tasks = sorted(cl.task.unique())
    mi = {m: i for i, m in enumerate(models)}
    ti = {t: j for j, t in enumerate(tasks)}
    N = np.zeros((len(models), len(tasks)))
    K = np.zeros_like(N)
    for _, r in cl.iterrows():
        N[mi[r.model_id], ti[r.task]] = r.attempts
        K[mi[r.model_id], ti[r.task]] = r.passes
    x, w = np.polynomial.hermite_e.hermegauss(41)
    w = w / w.sum()  # standard normal quadrature
    J = len(tasks)

    def nll(par):
        la, b = par[:J], par[J:]
        a = np.exp(la)
        z = a[None, :] * (x[:, None] - b[None, :])  # Q x J
        lp, lq = -np.logaddexp(0, -z), -np.logaddexp(0, z)
        ll = K[:, None, :] * lp[None] + (N - K)[:, None, :] * lq[None]  # I x Q x J
        li = special.logsumexp(ll.sum(axis=2) + np.log(w)[None, :], axis=1)
        prior = 0.5 * (la / 0.5) ** 2 + 0.5 * (b / 2.5) ** 2  # weak priors: log a ~ N(0, .5), b ~ N(0, 2.5)
        return -li.sum() + prior.sum()

    p0 = np.concatenate([np.zeros(J), -special.logit(np.clip((K.sum(0) + .5) / (N.sum(0) + 1), .01, .99))])
    res = optimize.minimize(nll, p0, method="L-BFGS-B")
    la, b = res.x[:J], res.x[J:]
    a = np.exp(la)
    try:
        H = optimize.approx_fprime  # noqa: F841  (SEs via inverse BFGS approximation)
        cov = res.hess_inv.todense()
        se = np.sqrt(np.clip(np.diag(cov), 0, None))
    except Exception:  # noqa: BLE001
        se = np.full(2 * J, np.nan)
    z = a[None, :] * (x[:, None] - b[None, :])
    lp, lq = -np.logaddexp(0, -z), -np.logaddexp(0, z)
    ll = (K[:, None, :] * lp[None] + (N - K)[:, None, :] * lq[None]).sum(2) + np.log(w)[None, :]
    post = np.exp(ll - special.logsumexp(ll, axis=1, keepdims=True))
    eap = post @ x
    sd = np.sqrt(np.clip(post @ x ** 2 - eap ** 2, 0, None))
    items = pd.DataFrame(dict(task=tasks, discrimination_a=a, a_se_log=se[:J], difficulty_b=b, b_se=se[J:],
                              new_task=[t in NEW for t in tasks], attempts=N.sum(0), pass_rate=K.sum(0) / N.sum(0)))
    mods = pd.DataFrame(dict(model_id=models, theta_eap=eap, theta_sd=sd, attempts=N.sum(1)))
    return items, mods, res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--include-experimental", action="store_true")
    a = ap.parse_args()
    ms, ss, cl = load(a.include_experimental)
    fig_vs_date(ss, "pass_rate", "ci95_lo", "ci95_hi", "Pass rate (all attempts, 55 tasks; Wilson 95% CI)",
                "fig1_passrate_vs_date", "BioTerm-Bench v1.1: pass rate vs model release date")
    items, mods, res = irt_2pl(cl)
    items.to_csv(os.path.join(A, "irt_items.csv"), index=False)
    mods = mods.merge(ss[["model_id", "display_name", "date", "size_class", "pass_rate"]], on="model_id")
    mods.to_csv(os.path.join(A, "irt_models.csv"), index=False)
    mods["lo"], mods["hi"] = mods.theta_eap - 1.96 * mods.theta_sd, mods.theta_eap + 1.96 * mods.theta_sd
    fig_vs_date(mods, "theta_eap", "lo", "hi", "2PL ability θ (EAP ± 1.96 SD)", "fig2_irt_ability_vs_date",
                "BioTerm-Bench v1.1: IRT ability vs model release date")
    fig, ax = plt.subplots(figsize=(7, 5), dpi=150)
    style_axes(ax)
    old = items[~items.new_task]
    ax.scatter(old.difficulty_b, old.discrimination_a, s=30, color="#257de0", edgecolor="white", linewidth=1, label="original 52 tasks")
    nw = items[items.new_task]
    ax.scatter(nw.difficulty_b, nw.discrimination_a, s=60, marker="D", color="#f47230", edgecolor="white", linewidth=1, label="3 new stat-genetics tasks (v1.1)")
    for _, r in items.iterrows():
        if r.new_task or r.discrimination_a > np.percentile(items.discrimination_a, 85) or r.difficulty_b > np.percentile(items.difficulty_b, 90):
            ax.annotate(r.task, (r.difficulty_b, r.discrimination_a), xytext=(4, 3), textcoords="offset points", fontsize=6, color=TXT2)
    ax.set_xlabel("Difficulty b (θ at 50% pass)", fontsize=9, color=TXT)
    ax.set_ylabel("Discrimination a", fontsize=9, color=TXT)
    ax.set_title("2PL item parameters", fontsize=11, color=TXT, loc="left")
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(os.path.join(FIG, f"fig3_irt_items.{ext}"))
    plt.close(fig)
    rep = ["# BioTerm-Bench v1.1: first statistical summary (auto-generated by scripts/analysis/analyze.py)\n\n",
           f"Included models: {ss.model_id.nunique()} ({'with' if a.include_experimental else 'without'} phase-5 experimental models); "
           f"trials counted: {int(ss.attempts.sum())}.\n\n## Regression on release date and size\n"]
    rep.append(regressions(ss, cl, ms))
    rep.append(f"\n## 2PL IRT (binomial, marginal ML with Gauss–Hermite quadrature; weak priors log a ~ N(0, 0.5), b ~ N(0, 2.5))\n"
               f"converged={res.success}, -logLik+prior={res.fun:.1f}. Items: analysis/irt_items.csv; models: analysis/irt_models.csv.\n\n")
    rep.append("Hardest items (largest b):\n\n" + items.sort_values("difficulty_b", ascending=False).head(8)[["task", "difficulty_b", "discrimination_a", "pass_rate"]].round(2).to_markdown(index=False) + "\n\n")
    rep.append("New tasks:\n\n" + items[items.new_task][["task", "difficulty_b", "discrimination_a", "pass_rate"]].round(2).to_markdown(index=False) + "\n")
    open(os.path.join(A, "stats_summary.md"), "w").write("".join(rep))
    print("".join(rep))


if __name__ == "__main__":
    sys.exit(main())
