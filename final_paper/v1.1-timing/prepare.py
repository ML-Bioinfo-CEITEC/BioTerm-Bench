"""Regenerate the Frontiers displays from the frozen analysis tables."""

from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from irt import fit
from matplotlib.dates import DateFormatter, MonthLocator
from matplotlib.ticker import PercentFormatter

OUT = Path(__file__).resolve().parent
A = next(p / "analysis" for p in OUT.parents if (p / "analysis" / "model_summary.csv").exists())
BLUE, TEAL, ORANGE, INK = "#225b91", "#007667", "#bc4c12", "#21364b"
mpl.rcParams.update(
    {
        "pdf.fonttype": 42,
        "font.size": 9,
        "text.color": INK,
        "axes.labelcolor": INK,
        "axes.edgecolor": "#a7b6c4",
        "xtick.color": INK,
        "ytick.color": INK,
        "legend.frameon": False,
    }
)


def save(fig, name):
    fig.savefig(OUT / (name + ".pdf"), bbox_inches="tight", pad_inches=0.07)
    plt.close(fig)


def axes():
    fig, ax = plt.subplots(figsize=(7.1, 3.65))
    fig.subplots_adjust(left=0.085, right=0.985, bottom=0.15, top=0.87)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color="#dce4ec", linewidth=0.65)
    ax.set_axisbelow(True)
    ax.tick_params(length=3, labelsize=8)
    return fig, ax


def label(ax, x, y, name, dx, dy):
    ax.annotate(
        name,
        (x, y),
        xytext=(dx, dy),
        textcoords="offset points",
        fontsize=8,
        va="center",
        ha="left" if dx > 0 else "right",
        arrowprops={"arrowstyle": "-", "lw": 0.65, "color": "#677e90", "shrinkA": 1, "shrinkB": 4},
    )


def plot_date(panel):
    fig, ax = axes()
    data = panel.dropna(subset=["release_date"]).copy()
    data.loc["gemma-4-einfra", "params_total_b"] = np.nan
    size = data.params_total_b
    for keep, colour, marker, name in [
        (size.le(15), TEAL, "D", "≤15B"),
        (size.gt(15) & size.le(40), BLUE, "o", ">15–40B"),
        (size.gt(40), ORANGE, "^", ">40B"),
        (size.isna(), "#79678d", "s", "Unverified size"),
    ]:
        d = data[keep]
        ax.scatter(
            d.release_date,
            d.rate,
            c=colour,
            marker=marker,
            s=39,
            lw=0.7,
            edgecolors="white",
            label=f"{name}  ({len(d)})",
            zorder=3,
        )
    for mid, text, dx, dy in [
        ("deepseek-v3", "DeepSeek-V3", -10, 39),
        ("gpt-oss-120b", "gpt-oss-120b", -15, 13),
        ("devstral-small-2507", "Devstral Small 2507", -7, 26),
        ("devstral-small-2-2512", "Devstral Small 2", -15, 24),
        ("qwen3.6-27b", "Qwen3.6-27B", -14, 0),
        ("gemma-4-12b", "Gemma 4 12B", 8, -20),
        ("granite-4.2-8b", "Granite 4.2 8B", -24, -16),
    ]:
        r = data.loc[mid]
        label(ax, r.release_date, r.rate, text, dx, dy)
    # name the leading models of at most 40B in the late-2026 cluster, in a column outside the axes
    fig.subplots_adjust(right=0.83)
    top = data.loc[["daisyrose-27b", "qwen4-35b-a3b", "inkling-2-mini", "qwen3.8-27b-einfra"]]
    # later releases first (short lines to the top slots), then the August-September group; each by pass rate
    top = top.assign(late=top.release_date.ge(pd.Timestamp("2026-10-01"))).sort_values(
        ["late", "rate"], ascending=False)
    ys = [1.0, 0.91, 0.82, 0.66]
    for (mid, r), yl in zip(top.iterrows(), ys):
        ax.annotate(r.display_name, (r.release_date, r.rate), xytext=(1.03, yl),
                    textcoords=("axes fraction", "data"), annotation_clip=False,
                    fontsize=7.5, va="center", ha="left",
                    arrowprops={"arrowstyle": "-", "lw": 0.45, "color": "#9aabba", "shrinkA": 0, "shrinkB": 3, "relpos": (0, 0.5)})
    ax.set(
        xlim=(pd.Timestamp("2024-06-02"), pd.Timestamp("2027-01-21")),
        ylim=(-0.038, 1.048),
        ylabel="Attempts passed",
        xlabel="Release date proxy",
    )
    ax.xaxis.set_major_locator(MonthLocator(bymonth=[1, 7]))
    ax.xaxis.set_major_formatter(DateFormatter("%b %Y"))
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.legend(
        loc="lower center",
        bbox_to_anchor=(0.5, 1.02),
        ncol=4,
        fontsize=8,
        columnspacing=1.6,
        handletextpad=0.3,
    )
    save(fig, "figure1")


def plot_panel(panel, cells, items, ability):
    # Both displays use identical rows, including the two separate Qwen3.8 deployments.
    models = ability.index
    names = panel.loc[models].display_name
    tasks = items.sort_values("difficulty_b").index
    y = np.arange(len(models))
    fig = plt.figure(figsize=(7.1, 7.55))
    ax = fig.add_axes([0.32, 0.06, 0.46, 0.89])
    for i in y[::2]:
        ax.axhspan(
            i - 0.5, i + 0.5, color="#f0f5f8", xmin=-0.67, xmax=1.48, clip_on=False, zorder=-2
        )
    ax.axvline(0, color="#8296aa", lw=0.85)
    ax.hlines(y, ability.low, ability.high, color=BLUE, lw=1.05)
    ax.scatter(ability["mean"], y, s=12, color=BLUE, edgecolors="white", lw=0.35, zorder=3)
    ax.set(
        yticks=y,
        yticklabels=names,
        ylim=(len(y) - 0.5, -0.5),
        xlim=(-max(4.4, -ability.low.min() + .2), max(4.4, ability.high.max() + .2)),
        xticks=[-4, -2, 0, 2, 4],
        xlabel="Latent ability θ",
    )
    ax.tick_params(axis="y", length=0, labelsize=7.6, pad=6)
    ax.tick_params(axis="x", labelsize=8, length=3)
    ax.spines[["top", "right", "left"]].set_visible(False)
    for x, name, align in [
        (-0.655, "Hosted configuration", "left"),
        (0.5, "Model ability", "center"),
        (1.45, "Mean  [95% interval]", "right"),
    ]:
        ax.text(x, 1.015, name, ha=align, transform=ax.transAxes, fontsize=8, weight="bold")
    for j, (m, lo, hi) in enumerate(ability.to_numpy()):
        ax.text(
            1.45,
            j,
            f"{m:z.2f}  [{lo:z.2f}, {hi:z.2f}]".replace("-", "−"),
            transform=ax.get_yaxis_transform(),
            va="center",
            ha="right",
            fontsize=7.4,
        )
    save(fig, "figure2")

    rates = (cells.passes / cells.attempts).unstack().loc[models, tasks]
    assert rates.count().sum() == len(cells)
    fig, ax = plt.subplots(figsize=(10.5, 11.0))
    fig.subplots_adjust(left=0.245, right=0.985, bottom=0.26, top=0.93)
    cmap = mpl.colors.LinearSegmentedColormap.from_list(
        "pass", ["#a63d22", "#e89453", "#fff1bd", "#6dbab6", "#006269"]
    )
    grid = ax.pcolormesh(rates.to_numpy(), cmap=cmap, vmin=0, vmax=1, lw=0.22, edgecolors="white")
    ax.set(
        yticks=y + 0.5,
        yticklabels=names,
        xticks=np.arange(len(tasks)) + 0.5,
        xticklabels=tasks,
        ylim=(len(y), 0),
    )
    ax.tick_params(axis="x", labelrotation=90, length=0, labelsize=8.5, pad=5)
    ax.tick_params(axis="y", length=0, labelsize=10, pad=5)
    ax.spines[:].set_visible(False)
    for t, tick in zip(tasks, ax.get_xticklabels()):
        if t.startswith("statgen-"):
            tick.set_color("#793679")
            tick.set_weight("bold")
    rows, cols = np.where(rates.isna())
    ax.scatter(cols + 0.5, rows + 0.5, marker="x", s=27, color=INK, lw=1.2)
    ax.text(0, 1.015, "Easier tasks", ha="left", transform=ax.transAxes, weight="bold", fontsize=11)
    ax.text(
        1, 1.015, "Harder tasks", ha="right", transform=ax.transAxes, weight="bold", fontsize=11
    )
    ax.text(
        -0.31, 1.015, "Hosted configuration", transform=ax.transAxes, weight="bold", fontsize=11
    )
    fig.text(0.02, 0.98, "Attempts passed", fontsize=11, weight="bold", va="center")
    cax = fig.add_axes([0.245, 0.976, 0.39, 0.012])
    bar = fig.colorbar(
        grid,
        cax=cax,
        orientation="horizontal",
        ticks=[0, 0.25, 0.5, 0.75, 1],
        format=PercentFormatter(1),
    )
    bar.outline.set_visible(False)
    bar.ax.tick_params(length=0, pad=3, labelsize=10)
    if len(rows):
        fig.text(0.70, 0.978, "×  No counted attempt", fontsize=11, va="center")
    fig.text(0.70, 0.953, "Statistical genetics", color="#793679", weight="bold", fontsize=10)
    save(fig, "figure3")


def plot_items(items):
    fig, ax = axes()
    for flag, colour, marker, name in [
        (False, BLUE, "o", "Other tasks"),
        (True, ORANGE, "D", "Statistical genetics"),
    ]:
        d = items[items.new_task == flag]
        ax.scatter(
            d.difficulty_b,
            d.discrimination_a,
            s=47 if flag else 28,
            color=colour,
            marker=marker,
            edgecolor="white",
            linewidth=0.65,
            label=name,
            zorder=3,
        )
    for task, name, dx, dy in [
        ("assembly-vs-reference-sv", "Structural variants", -12, 1),
        ("kmer-genome-profile", "Genome profiling", -6, -32),
        ("statgen-gwas-c", "Adjusted GWAS", 16, 5),
        ("statgen-prs-b", "Polygenic score", 20, -14),
        ("statgen-qc-pca-c", "Reference projection", 31, 2),
        ("hwe-exact-test-d", "Hardy–Weinberg test", 12, 6),
        ("tpm-normalize", "TPM normalisation", 3, 26),
    ]:
        r = items.loc[task]
        label(ax, r.difficulty_b, r.discrimination_a, name, dx, dy)
    ax.set(
        xlabel="Difficulty b   (ability at 50% probability of passing)",
        ylabel="Discrimination a",
        ylim=(0.56, max(3.22, items.discrimination_a.max() + .2)),
        xlim=(-3.32, 4.12),
    )
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.01), ncol=2, fontsize=8)
    save(fig, "figureS1")


def plot_local(trials, cells, items):
    local = trials[trials.model_id.eq("inkling-2-mini-laptop") & trials.counted.eq(1)]
    host = cells.loc["inkling-2-mini"]
    assert host.attempts.eq(4).all() and len(host) == len(local) == 55
    paired = local.set_index("task").join(host.passes, validate="one_to_one")
    assert paired.passes.notna().all()
    paired["timeout"] = paired.exception.eq("AgentTimeoutError")
    stats = cells.groupby(level="task").sum().join(items[["difficulty_b", "discrimination_a"]])
    rows = []
    for task, r in stats.sort_values("difficulty_b", ascending=False).iterrows():
        outcome = paired.loc[task]
        result = "Pass" if outcome.passed else "Fail"
        rows.append(
            [
                task,
                f"{int(r.passes)}/{int(r.attempts)}",
                f"{r.difficulty_b:.2f}",
                f"{r.discrimination_a:.2f}",
                f"{outcome.passes}/4",
                result,
                "Yes" if outcome.timeout else "No",
            ]
        )
    write_rows("tasks", rows)
    print(pd.crosstab(paired.passes, [paired.passed, paired.timeout]))
    fig, ax = plt.subplots(figsize=(7.0, 2.45))
    fig.subplots_adjust(left=0.13, right=0.98, bottom=0.14, top=0.76)
    for passed, timed, colour, marker, name in [
        (1, False, TEAL, "o", "Pass"),
        (1, True, TEAL, "D", "Pass at limit"),
        (0, True, ORANGE, "X", "Fail at limit"),
        (0, False, ORANGE, "s", "Other fail"),
    ]:
        d = paired[(paired.passed == passed) & (paired.timeout == timed)]
        x, y = [], []
        for n in range(5):
            row = paired[paired.passes == n].sort_values(
                ["passed", "timeout"], ascending=[False, True]
            )
            for i, t in enumerate(row.index):
                if t in d.index:
                    x.append(i)
                    y.append(n)
        ax.scatter(x, y, s=28, marker=marker, color=colour, label=name)
    for n, group in paired.groupby("passes"):
        ax.text(len(group) + 0.25, n, f"{group.passed.sum()}/{len(group)}", va="center", fontsize=8)
    ax.set(
        yticks=range(5),
        yticklabels=[f"{n} of 4" for n in range(5)],
        ylabel="Hosted passes",
        xlim=(-0.75, 50),
        ylim=(-0.5, 4.5),
        xticks=[],
    )
    ax.tick_params(length=0, labelsize=8)
    ax.spines[:].set_visible(False)
    for i in np.arange(0.5, 4):
        ax.axhline(i, lw=0.65, color="#dce4ec")
    ax.legend(
        loc="lower left",
        bbox_to_anchor=(-0.02, 1.04),
        fontsize=8,
        ncol=4,
        handletextpad=0.25,
        columnspacing=1.6,
        title="Laptop outcome per task",
        title_fontsize=9,
    )
    save(fig, "figureS3")  # laptop figure moved to the supplement


def sensitivity(panel, cells, trials):
    d = panel.dropna(subset=["release_date", "params_total_b"]).copy()
    d["years"] = (d.release_date - pd.Timestamp("2024-07-01")).dt.days / 365.25
    d["bits"] = np.log2(d.params_total_b)
    small = d[d.params_total_b.le(40)].drop("gemma-4-einfra")
    print(
        small.groupby(small.release_date.dt.year).rate.agg(
            ["size", "median", "max", lambda v: v.ge(0.9).sum()]
        )
    )
    equal = d.copy()
    equal["attempts"] = d.tasks_covered
    equal["passes"] = (cells.passes / cells.attempts).groupby(level=0).sum()
    revised = d.copy()
    flagged = trials[
        (trials.model_id == "deepseek-v3") & (trials.reason == "infra:BadRequestError")
    ]
    assert set(flagged.task) <= {"gtf-cds-integrity", "phylo-neighbor-joining", "statgen-qc-pca-c"}
    revised.loc["deepseek-v3", "attempts"] += len(flagged)
    rows = []
    for name, f in [
        ("Primary analysis", d),
        ("Equal weight per observed task", equal),
        (
            "Omit two potentially redundant deployments",
            d.drop(["gemma-4-einfra", "qwen3.8-27b-einfra"]),
        ),
        (r"At most 40B, omitting unconfirmed variant", small),
    ]:
        y = np.log((f.passes + 0.5) / (f.attempts - f.passes + 0.5))
        fit = sm.OLS(y, sm.add_constant(f[["years", "bits"]])).fit(cov_type="HC3")
        terms = [f"{fit.params[k]:.3f} ({fit.bse[k]:.3f})" for k in ["years", "bits"]]
        rows.append([name, len(f), *terms, f"{fit.rsquared:.3f}"])
    write_rows("sensitivity", rows)
    print(*rows, sep="\n")


def write_rows(name, rows):
    with (OUT / f"{name}.tex").open("w") as out:
        for row in rows:
            print(" & ".join(map(str, row)) + r" \\", file=out)


def wrap(value):
    return value.replace("_", r"\_").replace("/", r"/\allowbreak ").replace("-", r"-\allowbreak ")


def tables(data):
    profiles = pd.read_csv(OUT / "deployments.csv").set_index("model_id")
    assert set(data.index) == set(profiles.index) and profiles.index.is_unique
    sources = pd.read_csv(A / "models.csv").set_index("model_id")
    tags = {
        "openrouter": "L",
        "hf-repo": "H",
        "assumed-31b": "A",
        "openrouter-proxy": "P",
        "unknown": "--",
    }
    groups = {
        "included": "H",
        "laptop": "L",
        "excluded-budget": "B",
        "excluded-route": "R",
        "excluded-serving": "S",
        "experimental": "X",
    }
    # Longer attempts on selected failures do not form a separate model deployment.
    data = data.drop(index="inkling-2-mini-laptop-t60", errors="ignore")
    summary, runs = [], []
    for status, prefix in groups.items():
        subset = data[data.status == status].sort_values("release_date", kind="stable")
        for i, (mid, r) in enumerate(subset.iterrows(), 1):
            code = f"{prefix}{i:02}"
            p, s = profiles.loc[mid], sources.loc[mid]
            date = r.release_date.strftime("%Y-%m") if pd.notna(r.release_date) else "--"
            size = (
                f"{r.params_total_b:g}/{s.params_active_b:g}"
                if pd.notna(r.params_total_b)
                else "--"
            )
            frac = f"{int(r.passes)}/{r.attempts}" if r.attempts else "--"
            rate = f"{100 * r.rate:.1f}" if r.attempts else "--"
            k = f"{r.attempts_per_task_min}--{r.attempts_per_task_max}" if r.attempts else "--"
            if r.attempts and r.attempts_per_task_min == r.attempts_per_task_max:
                k = str(r.attempts_per_task_max)
            summary.append(
                [
                    code,
                    r.display_name,
                    date,
                    tags[s.date_source],
                    size,
                    r.tasks_covered,
                    k,
                    frac,
                    rate,
                ]
            )
            hw = "GPU unknown" if p.hardware == "Unknown" else p.hardware
            runs.append(
                [code, wrap(p.identifier), wrap(p.provider) + r"\newline " + hw, wrap(p.settings)]
            )
    write_rows("panel", summary)
    write_rows("runs", runs)


def main():
    data = pd.read_csv(A / "model_summary.csv", parse_dates=["release_date"]).set_index("model_id")
    trials = pd.read_csv(A / "trials.csv")
    cells = pd.read_csv(A / "counts_long.csv").set_index(["model_id", "task"])
    counted = trials[trials.counted == 1].groupby(["model_id", "task"]).passed.agg(["size", "sum"])
    assert counted.rename(columns={"size": "attempts", "sum": "passes"}).equals(
        cells[["attempts", "passes"]].sort_index()
    )
    totals = cells.groupby(level=0).sum()
    assert totals.attempts.eq(data.loc[totals.index].attempts).all()
    data["passes"] = totals.passes
    data["rate"] = data.passes / data.attempts
    assert np.allclose(data.rate, data.pass_rate, atol=0.000051, equal_nan=True)
    panel = data[data.status == "included"]
    items = pd.read_csv(A / "irt_items.csv").set_index("task")
    hosted = cells[cells.index.get_level_values(0).isin(panel.index)]
    by_task = hosted.groupby(level="task").sum()
    assert by_task.attempts.eq(items.attempts).all()
    assert np.allclose(by_task.passes / by_task.attempts, items.sort_index().pass_rate)
    # Compare like with like when counting repeat successes.
    design = hosted.attempts.unstack("task")
    complete = design.index[design.eq(4).all(axis=1)]
    repeat = hosted.passes.unstack("task").loc[complete]
    print("Fully repeated configurations:", complete.tolist())
    print("Pairs by successes:", repeat.stack().value_counts().sort_index().to_dict())
    print("Individual passes:", repeat.sum().sum(), "of", repeat.size * 4)
    print("Unanimous tasks:", repeat.columns[repeat.eq(4).all()].tolist())
    print(repeat[["statgen-gwas-c", "kmer-genome-profile"]])
    tables(data)
    sensitivity(panel, hosted, trials)
    plot_date(panel)
    items, ability = fit(hosted, items)
    ability.to_csv(OUT / "model_ability.csv")
    items.to_csv(OUT / "task_parameters.csv")
    plot_panel(panel, hosted, items, ability)
    plot_items(items)
    plot_local(trials, hosted, items)


if __name__ == "__main__":
    main()
