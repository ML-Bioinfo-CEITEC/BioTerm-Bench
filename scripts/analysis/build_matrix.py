#!/usr/bin/env python3
"""Build the BioTerm v1.1 analysis tables from the raw Harbor trial folders.

Inputs
  results_per_model/<job>/<trial>/result.json   (Harbor 0.25 trial results; job folders as synced)
  analysis/models.csv                            (model registry: which job folders belong to which model)
Outputs (analysis/)
  trials.csv          one row per trial of a registered model (all statuses), with counted/pass flags
  model_summary.csv   per model: coverage, attempts, pass rates (all 55 / old 52 / new 3), Wilson 95% CI
  counts_long.csv     model x task: attempts, passes (counted trials only) -> input for IRT / GLMM
  matrix_passrate.csv model x task pass rate (wide)

Counting rules (decided 2026-12-12/13):
  * a trial counts as an attempt when the verifier produced a reward (this includes AgentTimeoutError trials,
    whose output is still graded), or when the agent timed out without a reward (fail);
  * context-window overflow (BadRequestError "... exceeds maximum input length" / context length) = fail;
  * infrastructure errors (EnvironmentStartTimeoutError, RuntimeError, RateLimitError, CancelledError,
    InternalServerError, other BadRequestError, GKEExecStreamClosedError, ...) are NOT attempts;
  * pass = reward >= 1.0 (all tasks are binary).
A job folder belongs to a model if its name equals a registered prefix or starts with "<prefix>-"
(fill-v11 / fill-v11b / fill-v11c / a2 / v11new jobs merge into their base model).

    python3 scripts/analysis/build_matrix.py
"""
import csv
import glob
import json
import math
import os
from collections import defaultdict
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RES = os.path.join(ROOT, "results_per_model")
OUT = os.path.join(ROOT, "analysis")
NEW = {"statgen-prs-b", "statgen-gwas-c", "statgen-qc-pca-c"}
CTX_WORDS = ("maximum input length", "context length", "context_length", "maximum context", "too many tokens",
             "should not exceed max_num_tokens")  # DeepInfra wording, e.g. DeepSeek-V3 at 32k


def tasks55():
    d = os.path.join(ROOT, "tmp", "local-llm", "tasks55")
    if os.path.isdir(d):
        return sorted(os.listdir(d))
    raise SystemExit("task list not found: tmp/local-llm/tasks55")


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, c - h), min(1.0, c + h))


def minutes(a, b):
    try:
        f = lambda x: datetime.fromisoformat(x.replace("Z", "+00:00"))
        return (f(b) - f(a)).total_seconds() / 60
    except Exception:  # noqa: BLE001
        return None


def main():
    T = tasks55()
    tset = set(T)
    models = list(csv.DictReader(open(os.path.join(OUT, "models.csv"))))
    jobs = sorted(os.listdir(RES))
    owner = {}
    for m in models:
        for p in m["job_prefixes"].split(";"):
            p = p.strip()
            for j in jobs:
                if j == p or j.startswith(p + "-"):
                    if j in owner and owner[j] != m["model_id"]:
                        raise SystemExit(f"job {j} matched by {owner[j]} and {m['model_id']}")
                    owner[j] = m["model_id"]
    unowned = [j for j in jobs if j not in owner]
    rows = []
    for j, mid in sorted(owner.items()):
        for f in glob.glob(os.path.join(RES, j, "*", "result.json")):
            try:
                r = json.load(open(f))
            except (OSError, ValueError):
                continue
            t = r.get("task_name")
            if t not in tset:
                continue
            rew = ((r.get("verifier_result") or {}).get("rewards") or {}).get("reward")
            ei = r.get("exception_info") or {}
            exc = ei.get("exception_type") or ""
            msg = str(ei.get("exception_message") or "").lower()
            ctx = exc == "BadRequestError" and any(w in msg for w in CTX_WORDS)
            if rew is not None:
                counted, passed, why = True, int(float(rew) >= 1.0), "graded"
            elif exc == "AgentTimeoutError":
                counted, passed, why = True, 0, "timeout-no-reward"
            elif ctx:
                counted, passed, why = True, 0, "context-overflow"
            else:
                counted, passed, why = False, 0, "infra:" + (exc or "no-result")
            ar = r.get("agent_result") or {}
            ae = r.get("agent_execution") or {}
            rows.append(dict(model_id=mid, job=j, trial=os.path.basename(os.path.dirname(f)), task=t,
                             new_task=int(t in NEW), reward="" if rew is None else rew, exception=exc,
                             counted=int(counted), passed=passed, reason=why,
                             agent_min=minutes(ae.get("started_at"), ae.get("finished_at")),
                             n_input_tokens=ar.get("n_input_tokens"), n_output_tokens=ar.get("n_output_tokens"),
                             cost_usd=ar.get("cost_usd")))
    with open(os.path.join(OUT, "trials.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    cnt = defaultdict(lambda: [0, 0])
    for r in rows:
        if r["counted"]:
            c = cnt[(r["model_id"], r["task"])]
            c[0] += 1
            c[1] += r["passed"]
    with open(os.path.join(OUT, "counts_long.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["model_id", "task", "new_task", "attempts", "passes"])
        for (mid, t), (n, k) in sorted(cnt.items()):
            w.writerow([mid, t, int(t in NEW), n, k])
    with open(os.path.join(OUT, "matrix_passrate.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["model_id"] + T)
        for m in models:
            w.writerow([m["model_id"]] + [f"{cnt[(m['model_id'], t)][1] / cnt[(m['model_id'], t)][0]:.3f}"
                                          if cnt[(m["model_id"], t)][0] else "" for t in T])

    summ = []
    for m in models:
        mid = m["model_id"]
        mr = [r for r in rows if r["model_id"] == mid]
        cr = [r for r in mr if r["counted"]]
        per = {t: cnt[(mid, t)] for t in T if cnt[(mid, t)][0]}

        def rate(sel):
            n = sum(cnt[(mid, t)][0] for t in sel if (mid, t) in cnt)
            k = sum(cnt[(mid, t)][1] for t in sel if (mid, t) in cnt)
            return n, k

        n_all, k_all = rate(T)
        n_old, k_old = rate([t for t in T if t not in NEW])
        n_new, k_new = rate(sorted(NEW))
        lo, hi = wilson(k_all, n_all)
        macro = sum(k / n for n, k in per.values()) / len(per) if per else float("nan")
        att = [n for n, _ in per.values()]
        mins = [r["agent_min"] for r in cr if r["agent_min"] is not None]
        summ.append(dict(
            model_id=mid, display_name=m["display_name"], status=m["status"], release_date=m["release_date"],
            size_class=m["size_class"], params_total_b=m["params_total_b"], route=m["route"], origin=m["origin"],
            tasks_covered=len(per), missing_tasks=";".join(t for t in T if t not in per),
            attempts=n_all, attempts_per_task_min=min(att) if att else 0, attempts_per_task_max=max(att) if att else 0,
            attempts_per_task_mean=round(sum(att) / len(att), 2) if att else 0,
            pass_rate=round(k_all / n_all, 4) if n_all else "", ci95_lo=round(lo, 4), ci95_hi=round(hi, 4),
            pass_rate_task_macro=round(macro, 4), pass_rate_old52=round(k_old / n_old, 4) if n_old else "",
            pass_rate_new3=round(k_new / n_new, 4) if n_new else "", new3_attempts=n_new,
            timeouts=sum(1 for r in cr if r["exception"] == "AgentTimeoutError"),
            context_overflows=sum(1 for r in cr if r["reason"] == "context-overflow"),
            infra_errors_not_counted=sum(1 for r in mr if not r["counted"]),
            median_agent_min=round(sorted(mins)[len(mins) // 2], 2) if mins else "",
            note=m["note"]))
    with open(os.path.join(OUT, "model_summary.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(summ[0]))
        w.writeheader()
        w.writerows(summ)
    print(f"{len(rows)} trials from {len(owner)} job folders; {len(unowned)} unregistered folders: {unowned}")
    for s in summ:
        print(f"{s['status'][:12]:12s} {s['model_id'][:28]:28s} tasks={s['tasks_covered']:2d} n={s['attempts']:3d} "
              f"k/task={s['attempts_per_task_mean']} pass={s['pass_rate']} old52={s['pass_rate_old52']} new3={s['pass_rate_new3']}")


if __name__ == "__main__":
    main()
