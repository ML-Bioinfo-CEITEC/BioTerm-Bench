#!/usr/bin/env python3
"""One row per model configuration x task: the numbers behind Figure 3 (outcomes) and Figure 4 (time) of the paper.

    python3 scripts/analysis/outcome_table.py      # after build_matrix.py and timing.py

Reads analysis/models.csv, analysis/trials.csv and analysis/timing_trials.csv; writes analysis/task_model_outcomes.csv.
Counting follows build_matrix.py: an attempt is counted if it was graded, timed out, or overflowed the context window;
infrastructure errors are listed but are not attempts. Timing (from timing.py) exists for counted attempts of the
included configurations only; other rows leave those columns empty.
"""
import csv
import os
import statistics as st
from collections import defaultdict

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
A = os.path.join(ROOT, "analysis")


def mean(v):
    return round(st.mean(v), 3) if v else ""


def main():
    models = {r["model_id"]: r for r in csv.DictReader(open(os.path.join(A, "models.csv")))}
    timing = {(r["model_id"], r["job"], r["trial"]): r for r in csv.DictReader(open(os.path.join(A, "timing_trials.csv")))}
    cells = defaultdict(list)
    new = {}
    for r in csv.DictReader(open(os.path.join(A, "trials.csv"))):
        cells[(r["model_id"], r["task"])].append(r)
        new[r["task"]] = r["new_task"]
    out = []
    for (mid, task), rows in cells.items():
        m = models[mid]
        cnt = [r for r in rows if r["counted"] == "1"]
        timeout = [r for r in cnt if r["exception"] == "AgentTimeoutError"]
        passed = [r for r in cnt if r["passed"] == "1"]
        tp = [timing[(r["model_id"], r["job"], r["trial"])] for r in passed if (r["model_id"], r["job"], r["trial"]) in timing]
        ta = [timing[(r["model_id"], r["job"], r["trial"])] for r in cnt if (r["model_id"], r["job"], r["trial"]) in timing]
        infra = defaultdict(int)
        for r in rows:
            if r["counted"] != "1":
                infra[r["exception"] or "no-result"] += 1
        out.append({
            "model_id": mid, "display_name": m["display_name"], "status": m["status"], "route": m["route"],
            "release_date": m["release_date"], "task": task, "new_task": new[task],
            "attempts": len(cnt), "passes": len(passed),
            "pass_rate": round(len(passed) / len(cnt), 4) if cnt else "",
            "fail_wrong_output": sum(r["reason"] == "graded" and r["passed"] == "0" and r["exception"] != "AgentTimeoutError" for r in cnt),
            "fail_timeout": sum(r["passed"] == "0" for r in timeout),
            "passed_at_timeout": sum(r["passed"] == "1" for r in timeout),
            "fail_context_overflow": sum(r["reason"] == "context-overflow" for r in cnt),
            "infra_errors_not_counted": sum(infra.values()),
            "infra_error_types": ";".join(f"{k}:{v}" for k, v in sorted(infra.items())),
            "mean_agent_min_all": mean([float(t["wall_sec"]) / 60 for t in ta]),
            "mean_agent_min_passed": mean([float(t["wall_sec"]) / 60 for t in tp]),
            "mean_llm_min_passed": mean([float(t["llm_sec"]) / 60 for t in tp]),
            "mean_tool_min_passed": mean([float(t["tool_sec"]) / 60 for t in tp]),
            "mean_other_min_passed": mean([float(t["other_sec"]) / 60 for t in tp]),
            "mean_llm_requests_passed": mean([int(t["n_llm_requests"]) for t in tp]),
            "mean_input_tokens_all": mean([int(r["n_input_tokens"] or 0) for r in cnt]),
            "mean_output_tokens_all": mean([int(r["n_output_tokens"] or 0) for r in cnt]),
        })
    order = {s: i for i, s in enumerate(["included", "laptop", "excluded-budget", "excluded-serving", "excluded-route"])}
    out.sort(key=lambda r: (order.get(r["status"], 9), r["release_date"] or "9999", r["model_id"], r["task"]))
    path = os.path.join(A, "task_model_outcomes.csv")
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    inc = [r for r in out if r["status"] == "included"]
    print(f"{path}: {len(out)} rows ({len(inc)} for the {len({r['model_id'] for r in inc})} included configurations)")


if __name__ == "__main__":
    main()
