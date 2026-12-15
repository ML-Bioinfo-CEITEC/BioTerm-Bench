"""Where does an agent's time go? LLM inference vs tool (command) execution.

Timing is computed the same way for every trial, with scripts/cluster/add_timing.py (from the API request
times and the trajectory step timestamps), also for Anna's and Kuba's runs, whose TimedTerminus2 agent
recorded its own timing. On 345 of their trials the two agree exactly for LLM and wall time; the
reconstruction gives ~11% more tool time, because agent-side work between steps counts as tool time.
  llm_sec    sum of the API request times (waiting for the inference endpoint, incl. queueing)
  tool_sec   time between the model's answer and the next request: the commands running in the task
             container, including the wait the agent itself asked for (`duration` of each command)
  other_sec  agent wall time minus both: agent-side overhead, retries of failed requests, and a
             request still in flight when the agent was stopped at its time limit
All tool execution ran on the same CERIT Kubernetes cluster, so tool time is comparable across models.
LLM time is not a property of the model alone: it depends on the serving route (provider, GPU, load).

Outputs (analysis/):
  timing_trials.csv        one row per counted trial of an included model (committed; the summary and
                           the figures can be rebuilt from it without results_per_model/)
  timing_models.csv        per-model summary
  timing_summary.md        numbers for the text
  figures/fig4_timing_breakdown.{png,pdf}, figures/fig5_speed_strong_models.{png,pdf}

usage: uv run --with numpy,pandas,matplotlib python scripts/analysis/timing.py
"""
import csv
import json
import os

import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "analysis")
FIG = os.path.join(OUT, "figures")
RES = os.path.join(ROOT, "results_per_model")
TT = os.path.join(OUT, "timing_trials.csv")

# same palette and size encoding as analyze.py (dataviz reference palette, validated)
SIZE_STYLE = {"small": ("#257de0", "o", "≤15B"), "medium": ("#f47230", "s", "15–40B"),
              "large": ("#00b894", "^", ">40B / undisclosed (reference)")}
PART = {"llm": ("#257de0", "LLM inference"), "tool": ("#f47230", "tool execution"),
        "other": ("#bdbdbd", "other (overhead, retries)")}
ROUTE_SHORT = {"hf-router": "HFR", "hf-endpoint": "HF-EP", "openrouter": "OR", "einfra": "eInfra"}
TXT, TXT2 = "#191919", "#666666"
sys.path.insert(0, os.path.join(ROOT, "scripts", "cluster"))
import add_timing  # noqa: E402

STRONG = 0.85  # fig5: models that solve nearly the same tasks
MIN_PASSED = 5  # models with fewer passed trials are left out of the time-to-solution comparison


def extract():
    """Per-trial timing from the raw results; falls back to the committed CSV."""
    if not os.path.isdir(RES):
        return pd.read_csv(TT)
    inc = {m["model_id"] for m in csv.DictReader(open(os.path.join(OUT, "models.csv"))) if m["status"] == "included"}
    rows = []
    for r in csv.DictReader(open(os.path.join(OUT, "trials.csv"))):
        if r["model_id"] not in inc or r["counted"] != "1":
            continue
        tdir = os.path.join(RES, r["job"], r["trial"])
        res = json.load(open(os.path.join(tdir, "result.json")))
        ar = res.get("agent_result") or {}
        t, _ = add_timing.timing_for(tdir, force=True)
        recon = t is not None
        if t is None:  # no trajectory: keep what the agent recorded
            t = (ar.get("metadata") or {}).get("timing") or {}
        wall = t.get("agent_wall_sec")
        llm, tool = t.get("llm_sec"), t.get("tool_sec")
        if wall is None or llm is None or tool is None:
            continue
        rows.append(dict(model_id=r["model_id"], job=r["job"], trial=r["trial"], task=r["task"],
                         passed=int(r["passed"]), reason=r["reason"], wall_sec=round(wall, 2),
                         llm_sec=round(llm, 2), tool_sec=round(tool, 2),
                         other_sec=round(max(wall - llm - tool, 0.0), 2),
                         n_llm_requests=t.get("n_llm_requests"), n_tool_batches=t.get("n_tool_batches"),
                         requested_wait_sec=t.get("tool_requested_wait_sec"),
                         n_output_tokens=ar.get("n_output_tokens"),
                         reconstructed=int(recon)))
    df = pd.DataFrame(rows)
    df.to_csv(TT, index=False)
    return df


def task_adjusted(df, col):
    """log(time) = model + task on passed trials; returns exp(model effect), centred on the geometric mean
    over models, with an approximate 95% CI. 1.0 = typical speed, 0.5 = twice as fast on the same tasks."""
    d = df[df[col] > 0]
    ms, ts = sorted(d.model_id.unique()), sorted(d.task.unique())
    mi = {m: i for i, m in enumerate(ms)}
    ti = {t: i for i, t in enumerate(ts)}
    X = np.zeros((len(d), len(ms) + len(ts) - 1))
    for k, (m, t) in enumerate(zip(d.model_id, d.task)):
        X[k, mi[m]] = 1
        if ti[t] > 0:
            X[k, len(ms) + ti[t] - 1] = 1
    y = np.log(d[col].to_numpy())
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ beta
    s2 = resid @ resid / (len(y) - X.shape[1])
    cov = s2 * np.linalg.pinv(X.T @ X)
    b = beta[:len(ms)]
    centre = b.mean()
    se = np.sqrt(np.diag(cov)[:len(ms)])
    return pd.DataFrame({"model_id": ms, f"rel_{col}": np.exp(b - centre),
                         f"rel_{col}_lo": np.exp(b - centre - 1.96 * se),
                         f"rel_{col}_hi": np.exp(b - centre + 1.96 * se)})


def summarise(df):
    ms = pd.read_csv(os.path.join(OUT, "model_summary.csv"))
    ms = ms[ms.status == "included"][["model_id", "display_name", "release_date", "size_class", "route",
                                        "pass_rate"]]
    g = df.groupby("model_id")
    allt = pd.DataFrame({
        "trials": g.size(),
        "llm_share_all": g.llm_sec.sum() / g.wall_sec.sum(),
        "tool_share_all": g.tool_sec.sum() / g.wall_sec.sum(),
        "median_turns_all": g.n_llm_requests.median(),
        "sec_per_llm_call": g.llm_sec.sum() / g.n_llm_requests.sum(),
        "output_tok_per_llm_sec": g.n_output_tokens.sum() / g.llm_sec.sum(),
        "tool_per_batch": g.tool_sec.sum() / g.n_tool_batches.sum(),
        "requested_wait_share": g.requested_wait_sec.sum() / g.tool_sec.sum(),
    })
    p = df[df.passed == 1].groupby("model_id")
    pas = pd.DataFrame({
        "passed": p.size(),
        "mean_min_passed": p.wall_sec.mean() / 60, "median_min_passed": p.wall_sec.median() / 60,
        "mean_llm_min_passed": p.llm_sec.mean() / 60, "mean_tool_min_passed": p.tool_sec.mean() / 60,
        "mean_other_min_passed": p.other_sec.mean() / 60, "median_turns_passed": p.n_llm_requests.median(),
    })
    out = ms.merge(allt, left_on="model_id", right_index=True).merge(pas, left_on="model_id",
                                                                      right_index=True, how="left")
    ok = out.model_id[out.passed >= MIN_PASSED]
    dp = df[(df.passed == 1) & df.model_id.isin(ok)]
    for col in ("wall_sec", "llm_sec", "tool_sec"):
        out = out.merge(task_adjusted(dp, col), on="model_id", how="left")
    out = out.sort_values("pass_rate", ascending=False)
    out.round(4).to_csv(os.path.join(OUT, "timing_models.csv"), index=False)
    return out, dp


def label(r):
    rt = ROUTE_SHORT.get(r.route, r.route)
    name = r.display_name
    if f"({rt})" in name or ("OpenRouter" in name and rt == "OR"):  # route already in the name
        return f"{name}, {r.pass_rate:.2f}"
    return f"{name} ({rt}, {r.pass_rate:.2f})"


def style_axes(ax, grid="x"):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#bbbbbb")
    ax.tick_params(colors=TXT2, labelsize=7)
    ax.grid(axis=grid, color="#eeeeee", linewidth=0.8)
    ax.set_axisbelow(True)


def fig_breakdown(out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    d = out[out.passed >= MIN_PASSED].sort_values("pass_rate")
    fig, ax = plt.subplots(figsize=(7.2, 0.19 * len(d) + 1.3))
    y = np.arange(len(d))
    left = np.zeros(len(d))
    for key in ("llm", "tool", "other"):
        v = d[f"mean_{key}_min_passed"].to_numpy()
        col, lab = PART[key]
        ax.barh(y, v, left=left, height=0.72, color=col, edgecolor="white", linewidth=1.0, label=lab)
        left += v
    for yy, tot, r in zip(y, left, d.itertuples()):
        ax.text(tot + 0.08, yy, f"{tot:.1f}", va="center", fontsize=6, color=TXT2)
    ax.set_yticks(y)
    ax.set_yticklabels([label(r) for r in d.itertuples()], fontsize=6.5, color=TXT)
    ax.set_ylim(-0.7, len(d) - 0.3)
    ax.set_xlabel("mean agent time per solved trial (minutes)", fontsize=8, color=TXT)
    style_axes(ax, "x")
    ax.tick_params(axis="y", length=0)
    ax.legend(loc="lower right", fontsize=7, frameon=False)
    ax.set_title("Where the time goes on solved tasks", fontsize=8, color=TXT, loc="left")
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(os.path.join(FIG, f"fig4_timing_breakdown.{ext}"), dpi=200)
    plt.close(fig)


def fig_dots(out):
    """Strong models only (pass rate >= STRONG, so they solve nearly the same tasks): relative total,
    LLM and tool time per solved task, task-adjusted, log scale."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    d = out[(out.pass_rate >= STRONG) & out.rel_wall_sec.notna()].sort_values("rel_wall_sec", ascending=False)
    fig, ax = plt.subplots(figsize=(6.4, 0.27 * len(d) + 1.4))
    y = np.arange(len(d))
    ax.hlines(y, d[["rel_llm_sec", "rel_tool_sec", "rel_wall_sec"]].min(axis=1),
              d[["rel_llm_sec", "rel_tool_sec", "rel_wall_sec"]].max(axis=1), color="#e3e3e3", lw=1, zorder=1)
    ax.errorbar(d.rel_wall_sec, y, xerr=[d.rel_wall_sec - d.rel_wall_sec_lo, d.rel_wall_sec_hi - d.rel_wall_sec],
                fmt="none", ecolor="#9a9a9a", elinewidth=0.9, capsize=2, zorder=2)
    ax.scatter(d.rel_llm_sec, y, s=30, marker="o", color=PART["llm"][0], edgecolor="white", linewidth=1.2,
               zorder=3, label="LLM inference")
    ax.scatter(d.rel_tool_sec, y, s=30, marker="s", color=PART["tool"][0], edgecolor="white", linewidth=1.2,
               zorder=3, label="tool execution")
    ax.scatter(d.rel_wall_sec, y, s=46, marker="D", color=TXT, edgecolor="white", linewidth=1.2, zorder=4,
               label="total (95% CI)")
    ax.axvline(1, color="#bbbbbb", lw=0.8, ls="--", zorder=0)
    ax.set_xscale("log")
    from matplotlib.ticker import NullLocator
    ax.xaxis.set_minor_locator(NullLocator())
    ax.set_xticks([0.25, 0.5, 1, 2, 4])
    ax.set_xticklabels(["0.25×", "0.5×", "1×", "2×", "4×"])
    ax.set_yticks(y)
    ax.set_yticklabels([label(r) for r in d.itertuples()], fontsize=6.5, color=TXT)
    ax.set_ylim(-0.7, len(d) - 0.3)
    ax.set_xlabel("time per solved task relative to the panel\n(task-adjusted; 1× = geometric mean of all "
                  f"{out.rel_wall_sec.notna().sum()} models with ≥{MIN_PASSED} solved trials)", fontsize=7, color=TXT)
    style_axes(ax, "x")
    ax.tick_params(axis="y", length=0)
    ax.legend(fontsize=6.5, frameon=False, loc="upper right")
    ax.set_title(f"How fast the strongest models (pass rate ≥{STRONG:.2f}) solve a task", fontsize=8,
                 color=TXT, loc="left")
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(os.path.join(FIG, f"fig5_speed_strong_models.{ext}"), dpi=200)
    plt.close(fig)


def write_summary(df, out, dp):
    tot = df[["wall_sec", "llm_sec", "tool_sec", "other_sec"]].sum()
    pas = df[df.passed == 1]
    tp = pas[["wall_sec", "llm_sec", "tool_sec", "other_sec"]].sum()
    d = out[out.rel_wall_sec.notna()]
    rho = d[["pass_rate", "rel_wall_sec", "rel_llm_sec", "rel_tool_sec"]].corr(method="spearman")
    strong = d[d.pass_rate >= STRONG].sort_values("rel_wall_sec")
    L = ["# Agent time: LLM inference vs tool execution", "",
         f"Counted trials of included models: {len(df)}; timing computed one way for all of them "
         f"({int(df.reconstructed.sum())} from the trajectory; {len(df) - int(df.reconstructed.sum())} without "
         "a trajectory use the agent's own record).", "",
         "Check against TimedTerminus2's own records (345 trials of Anna's and Kuba's runs): LLM and wall "
         "time identical; tool time 11% higher in the reconstruction (agent-side work between steps).", "",
         "## Share of agent wall time", "",
         "| | LLM | tool | other |", "|---|---|---|---|",
         f"| all counted trials | {tot.llm_sec / tot.wall_sec:.0%} | {tot.tool_sec / tot.wall_sec:.0%} | "
         f"{tot.other_sec / tot.wall_sec:.0%} |",
         f"| solved trials | {tp.llm_sec / tp.wall_sec:.0%} | {tp.tool_sec / tp.wall_sec:.0%} | "
         f"{tp.other_sec / tp.wall_sec:.0%} |", "",
         f"Per-model LLM share (all trials): median {out.llm_share_all.median():.0%}, range "
         f"{out.llm_share_all.min():.0%}–{out.llm_share_all.max():.0%}.", "",
         f"Tool time is mostly waiting the agent asked for: the `duration` the agent set on its commands "
         f"adds up to {df.requested_wait_sec.sum() / df.tool_sec.sum():.0%} of all tool time. Per model, "
         "tool seconds per command batch range "
         f"{(out.tool_per_batch).min():.1f}–{(out.tool_per_batch).max():.1f} s (median "
         f"{out.tool_per_batch.median():.1f}); the longest belong to older models that ask to wait minutes.", "",
         "## Time to solution", "",
         f"Solved trials: median {pas.wall_sec.median() / 60:.1f} min (IQR "
         f"{pas.wall_sec.quantile(.25) / 60:.1f}–{pas.wall_sec.quantile(.75) / 60:.1f}), "
         f"median {pas.n_llm_requests.median():.0f} LLM turns.", "",
         f"Task-adjusted relative time (log time = model + task, solved trials, {len(d)} models with "
         f"≥{MIN_PASSED} solved trials). Spearman correlation with pass rate:", "",
         f"- total time: {rho.loc['pass_rate', 'rel_wall_sec']:+.2f}",
         f"- LLM time: {rho.loc['pass_rate', 'rel_llm_sec']:+.2f}",
         f"- tool time: {rho.loc['pass_rate', 'rel_tool_sec']:+.2f}", "",
         f"Models with pass rate ≥{STRONG:.2f}, fastest first (relative total time, LLM, tool; 1 = panel mean):", "",
         "| Model | Route | Pass | Rel. total | Rel. LLM | Rel. tool | Mean min/solved | Median turns |",
         "|---|---|---|---|---|---|---|---|"]
    for r in strong.itertuples():
        L.append(f"| {r.display_name} | {ROUTE_SHORT.get(r.route, r.route)} | {r.pass_rate:.2f} | "
                 f"{r.rel_wall_sec:.2f} | {r.rel_llm_sec:.2f} | {r.rel_tool_sec:.2f} | "
                 f"{r.mean_min_passed:.1f} | {r.median_turns_passed:.0f} |")
    L += ["", "## Caveats", "",
          "- LLM time measures model + serving: the same weights are faster or slower on another provider "
          "or GPU, and shared endpoints add queueing. Compare LLM time within a route, or treat it as "
          "'as deployed'.",
          "- Tool time is comparable across models (one cluster) but is mostly the agent's own choice: "
          "how many commands it runs and how long it asks to wait for each.",
          "- Time-to-solution uses solved trials only, adjusted for the task, so it compares models on the "
          "tasks they can do; weak models are compared on easier tasks.",
          "- 'Other' includes a request still running when the agent hit its time limit, so it is large "
          "for timeouts and small for solved trials."]
    open(os.path.join(OUT, "timing_summary.md"), "w").write("\n".join(L) + "\n")


def main():
    df = extract()
    out, dp = summarise(df)
    fig_breakdown(out)
    fig_dots(out)
    write_summary(df, out, dp)
    print(open(os.path.join(OUT, "timing_summary.md")).read())


if __name__ == "__main__":
    main()
