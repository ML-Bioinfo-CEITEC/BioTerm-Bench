"""Agent-time displays for the Frontiers draft (Figure 4 and Supplementary Figure S2) and the numbers in Results.

Reads analysis/timing_trials.csv (scripts/analysis/timing.py in the repository) and restricts it to the hosted
configurations in this draft (model_ability.csv), so the numbers match the rest of the paper.
Per attempt: LLM time = summed API request times; tool time = from each model reply to the next request
(commands in the task container, including the wait the agent requested); other = the remainder.

usage: uv run --with numpy,pandas,matplotlib python timing_figures.py
"""

from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import NullLocator

OUT = Path(__file__).resolve().parent
A = next(p / "analysis" for p in [OUT, *OUT.parents] if (p / "analysis" / "timing_trials.csv").exists())
BLUE, TEAL, ORANGE, INK = "#225b91", "#007667", "#bc4c12", "#21364b"  # same palette as prepare.py
GREY = "#c5ced6"
ROUTE = {"einfra": "eInfra", "openrouter": "OR", "hf-router": "HFR", "hf-endpoint": "HF-EP"}
STRONG, MIN_PASSED = 0.85, 5
mpl.rcParams.update({"pdf.fonttype": 42, "font.size": 8, "text.color": INK, "axes.labelcolor": INK,
                     "axes.edgecolor": "#a7b6c4", "xtick.color": INK, "ytick.color": INK,
                     "legend.frameon": False})


def task_adjusted(d, col):
    """log(time) = configuration + task on passed attempts; exp(effect) relative to the geometric mean."""
    d = d[d[col] > 0]
    ms, ts = sorted(d.model_id.unique()), sorted(d.task.unique())
    mi, ti = {m: i for i, m in enumerate(ms)}, {t: i for i, t in enumerate(ts)}
    X = np.zeros((len(d), len(ms) + len(ts) - 1))
    for k, (m, t) in enumerate(zip(d.model_id, d.task)):
        X[k, mi[m]] = 1
        if ti[t]:
            X[k, len(ms) + ti[t] - 1] = 1
    y = np.log(d[col].to_numpy())
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    r = y - X @ beta
    # Intervals use the same contrast (model minus panel mean) as the estimates.
    cov = (r @ r / (len(y) - X.shape[1])) * np.linalg.pinv(X.T @ X)
    contrast = np.eye(len(ms)) - 1 / len(ms)
    se = np.sqrt(np.diag(contrast @ cov[:len(ms), :len(ms)] @ contrast.T))
    b = beta[: len(ms)] - beta[: len(ms)].mean()
    return pd.DataFrame({"model_id": ms, col: np.exp(b), col + "_lo": np.exp(b - 1.96 * se),
                         col + "_hi": np.exp(b + 1.96 * se)}).set_index("model_id")


def name(r):
    n = r.display_name.replace(" (OpenRouter)", "").replace(" (eInfra)", "")
    return f"{n} ({ROUTE[r.route]}, {r.rate:.2f})"


def main():
    panel = pd.read_csv(OUT / "model_ability.csv").iloc[:, 0]
    meta = pd.read_csv(A / "model_summary.csv").set_index("model_id").loc[panel]
    df = pd.read_csv(A / "timing_trials.csv")
    df = df[df.model_id.isin(panel)]
    ok = df[df.passed == 1].groupby("model_id").size()
    ok = ok[ok >= MIN_PASSED].index
    dp = df[(df.passed == 1) & df.model_id.isin(ok)]
    rel = task_adjusted(dp, "wall_sec").join(task_adjusted(dp, "llm_sec")).join(task_adjusted(dp, "tool_sec"))
    g = dp.groupby("model_id")
    mean = pd.DataFrame({k: g[k + "_sec"].mean() / 60 for k in ("llm", "tool", "other")})
    tab = meta.join(mean).join(rel).loc[ok]
    tab["rate"] = meta.pass_rate

    # ---- numbers for the text
    def total(d, c):
        return d[c].sum()

    pas = df[df.passed == 1]
    ga = df.groupby("model_id")
    per_batch = (ga.tool_sec.sum() / ga.n_tool_batches.sum()).rename("tool_per_batch")
    per_call = (ga.llm_sec.sum() / ga.n_llm_requests.sum()).rename("llm_per_call")
    lines = [
        f"configurations {df.model_id.nunique()}, counted attempts {len(df)}, passed {len(pas)}",
        (f"share all: llm {total(df,'llm_sec')/total(df,'wall_sec'):.3f} tool {total(df,'tool_sec')/total(df,'wall_sec'):.3f} "
        f"other {total(df,'other_sec')/total(df,'wall_sec'):.3f}"),
        f"share passed: llm {total(pas,'llm_sec')/total(pas,'wall_sec'):.3f} tool {total(pas,'tool_sec')/total(pas,'wall_sec'):.3f}",
        f"requested wait / tool: {total(df,'requested_wait_sec')/total(df,'tool_sec'):.3f}",
        (f"passed attempt: median {pas.wall_sec.median()/60:.2f} min, IQR {pas.wall_sec.quantile(.25)/60:.2f}-"
        f"{pas.wall_sec.quantile(.75)/60:.2f}, median turns {pas.n_llm_requests.median():.0f}"),
        (f"llm share per config: median {(ga.llm_sec.sum()/ga.wall_sec.sum()).median():.3f} range "
        f"{(ga.llm_sec.sum()/ga.wall_sec.sum()).min():.3f}-{(ga.llm_sec.sum()/ga.wall_sec.sum()).max():.3f}"),
        (f"spearman rel total vs rate (n={len(tab)}): {tab[['rate','wall_sec']].corr('spearman').iloc[0,1]:.2f}; "
        f"llm {tab[['rate','llm_sec']].corr('spearman').iloc[0,1]:.2f}; "
        f"tool {tab[['rate','tool_sec']].corr('spearman').iloc[0,1]:.2f}"),
        "",
        "strong configurations (rel total, lo, hi, rel llm, rel tool, mean min, llm s/call, tool s/batch):",
    ]
    st = tab[tab.rate >= STRONG].sort_values("wall_sec")
    for m, r in st.iterrows():
        lines.append(f"  {r.display_name:28s} {r.rate:.3f} {r.wall_sec:.2f} [{r.wall_sec_lo:.2f},{r.wall_sec_hi:.2f}] "
                     f"llm {r.llm_sec:.2f} tool {r.tool_sec:.2f} mean {r[['llm','tool','other']].sum():.2f} "
                     f"{per_call[m]:.1f}s/call {per_batch[m]:.1f}s/batch")
    lines += ["", "tool s/batch, top and 2026 range:"]
    pb = per_batch.to_frame().join(meta[["display_name", "release_date"]])
    lines += [f"  {r.display_name:28s} {r.release_date} {r.tool_per_batch:.1f}"
              for _, r in pb.sort_values("tool_per_batch", ascending=False).head(5).iterrows()]
    y26 = pb[pb.release_date >= "2026-01-01"].tool_per_batch
    lines.append(f"  2026 releases: {y26.min():.1f}-{y26.max():.1f}, median {y26.median():.1f} (n={len(y26)})")
    y25 = pb[pb.release_date < "2026-01-01"].tool_per_batch
    lines.append(f"  pre-2026 releases: {y25.min():.1f}-{y25.max():.1f}, median {y25.median():.1f} (n={len(y25)})")
    (OUT / "timing_numbers.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))

    # ---- Figure 4: where the time goes, configurations with >= MIN_PASSED passed attempts
    d = tab.sort_values("rate")
    txt, txt2 = "#191919", "#666666"  # design of analysis/figures/fig4_timing_breakdown (repository)
    parts = (("llm", "#257de0", "LLM inference"), ("tool", "#f47230", "tool execution"),
             ("other", "#bdbdbd", "other (overhead, retries)"))
    fig, ax = plt.subplots(figsize=(7.2, 0.19 * len(d) + 0.9))
    y = np.arange(len(d))
    left = np.zeros(len(d))
    for key, col, lab in parts:
        ax.barh(y, d[key], left=left, height=0.72, color=col, edgecolor="white", linewidth=1.0, label=lab)
        left += d[key].to_numpy()
    for yy, tot in zip(y, left):
        ax.text(tot + 0.08, yy, f"{tot:.1f}", va="center", fontsize=6, color=txt2)
    ax.set_yticks(y, [name(r) for r in d.itertuples()], fontsize=6.5, color=txt)
    ax.set_ylim(-0.7, len(d) - 0.3)
    ax.set_xlabel("mean agent time per passed attempt (minutes)", fontsize=8, color=txt)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_color("#bbbbbb")
    ax.tick_params(colors=txt2, labelsize=7)
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="x", color="#eeeeee", linewidth=0.8)
    ax.set_axisbelow(True)
    ax.legend(loc="center right", fontsize=7, frameon=False)
    fig.tight_layout()
    fig.savefig(OUT / "figure4.pdf", bbox_inches="tight", pad_inches=0.07)
    plt.close(fig)

    # ---- Figure S2: relative time of the strongest configurations, task-adjusted
    d = st.sort_values("wall_sec", ascending=False)
    fig, ax = plt.subplots(figsize=(6.2, 0.25 * len(d) + 0.9))
    y = np.arange(len(d))
    cols = ["llm_sec", "tool_sec", "wall_sec"]
    ax.hlines(y, d[cols].min(axis=1), d[cols].max(axis=1), color="#e3e9ef", lw=1, zorder=1)
    ax.errorbar(d.wall_sec, y, xerr=[d.wall_sec - d.wall_sec_lo, d.wall_sec_hi - d.wall_sec], fmt="none",
                ecolor="#8597a8", elinewidth=0.9, capsize=2, zorder=2)
    ax.scatter(d.llm_sec, y, s=26, marker="o", color=BLUE, edgecolor="white", lw=1, zorder=3, label="Language model")
    ax.scatter(d.tool_sec, y, s=26, marker="s", color=ORANGE, edgecolor="white", lw=1, zorder=3, label="Commands")
    ax.scatter(d.wall_sec, y, s=40, marker="D", color=INK, edgecolor="white", lw=1, zorder=4,
               label="Total (95% interval)")
    ax.axvline(1, color="#a7b6c4", lw=0.8, ls="--", zorder=0)
    ax.set_xscale("log")
    ax.xaxis.set_minor_locator(NullLocator())
    ax.set_xticks([0.25, 0.5, 1, 2, 4], ["0.25×", "0.5×", "1×", "2×", "4×"])
    ax.set_yticks(y, [name(r) for r in d.itertuples()], fontsize=7)
    ax.set_ylim(-0.6, len(d) - 0.4)
    ax.set_xlabel("Time per passed attempt relative to the panel, adjusted for task")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="x", color="#dce4ec", lw=0.65)
    ax.set_axisbelow(True)
    ax.tick_params(axis="y", length=0)
    ax.legend(loc="center right", fontsize=7)
    fig.tight_layout()
    fig.savefig(OUT / "figureS2.pdf", bbox_inches="tight", pad_inches=0.07)
    plt.close(fig)


if __name__ == "__main__":
    main()
