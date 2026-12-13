#!/usr/bin/env python3
"""Build a task-subset dir for a phase-2 job: the tasks a base job has no scored trial for,
plus the always-included (new) tasks. Prints "<n_tasks> <base_spend_usd>".

    python3 missing_tasks.py --tasks-root /work/tasks55 --out /work/subsets/<job> \
        [--base-job /work/jobs/<base>] [--price-key <model>] [--only-always] \
        --always statgen-prs-b,statgen-gwas-c,statgen-qc-pca-c

A task counts as covered if any trial of the base job has a verifier reward (AgentTimeoutError
trials normally have reward 0 and count as covered). Harbor 0.25 cannot resume a job whose model
config changed, so missing trials are re-run as a new job on this subset (merged in the analysis).
"""
import argparse
import glob
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def covered(base_job):
    done = set()
    for f in glob.glob(os.path.join(base_job, "*", "result.json")):
        try:
            r = json.load(open(f))
        except (OSError, ValueError):
            continue
        rew = ((r.get("verifier_result") or {}).get("rewards") or {}).get("reward")
        if rew is not None and r.get("task_name"):
            done.add(r["task_name"])
    return done


def base_spend(base_job, key):
    if not key or not base_job or not os.path.isdir(base_job):
        return 0.0
    import budget_guard as bg
    try:
        pin, pout = bg.load_price(key)
    except Exception:  # noqa: BLE001
        return 0.0
    return bg.spend(base_job, pin, pout)[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tasks-root", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--base-job", action="append", default=[], help="repeatable: tasks covered by any are skipped")
    ap.add_argument("--price-key")
    ap.add_argument("--always", default="")
    ap.add_argument("--only-always", action="store_true")
    a = ap.parse_args()
    all_tasks = sorted(d for d in os.listdir(a.tasks_root) if os.path.isdir(os.path.join(a.tasks_root, d)))
    always = [t for t in a.always.split(",") if t]
    if a.only_always:
        want = always
    else:
        have = set().union(*(covered(b) for b in a.base_job if os.path.isdir(b))) if a.base_job else set()
        want = sorted((set(all_tasks) - have) | set(always))
    shutil.rmtree(a.out, ignore_errors=True)
    os.makedirs(a.out)
    for t in want:
        os.symlink(os.path.join(a.tasks_root, t), os.path.join(a.out, t))
    print(len(want), f"{sum(base_spend(b, a.price_key) for b in a.base_job):.4f}")


if __name__ == "__main__":
    main()
