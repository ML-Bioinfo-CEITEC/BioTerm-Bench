"""Kill a Harbor job when its estimated spend exceeds a budget.

Runs next to one `harbor run` (started by overnight.sh). Every 30 s it sums the tokens
of finished trials in the job directory and prices them with prices.tsv. All input tokens
are priced at the full rate (cache discounts ignored), so the estimate is on the high
side. It also uses litellm's recorded cost_usd when that is larger. Once spend >= budget,
it kills the harbor process(es) of this job and writes <job>/BUDGET_EXCEEDED.

Overshoot is bounded by the trials still running at that moment (at most -n of them, each
limited by the agent timeout and by max_tokens per call).

usage: python3 budget_guard.py <job-dir> <model-as-in-prices.tsv> <budget-usd> <harbor-pid>
"""

import glob
import json
import os
import signal
import sys
import time

PRICES = "/work/cluster/prices.tsv"


def load_price(model):
    for line in open(PRICES):
        if line.startswith("#") or not line.strip():
            continue
        name, pin, pout, *_ = line.rstrip("\n").split("\t")
        if name == model:
            return float(pin), float(pout)
    raise SystemExit(f"budget_guard: no price for {model} in {PRICES}")


def spend(job_dir, pin, pout):
    tok_in = tok_out = recorded = 0.0
    n = 0
    for f in glob.glob(os.path.join(job_dir, "*", "result.json")):
        try:
            ar = json.load(open(f)).get("agent_result") or {}
        except (OSError, ValueError):
            continue
        n += 1
        tok_in += ar.get("n_input_tokens") or 0
        tok_out += ar.get("n_output_tokens") or 0
        recorded += ar.get("cost_usd") or 0
    est = tok_in / 1e6 * pin + tok_out / 1e6 * pout
    return max(est, recorded), n


def alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def main():
    job_dir, model, budget, pid = sys.argv[1], sys.argv[2], float(sys.argv[3]), int(sys.argv[4])
    pin, pout = load_price(model)
    last = -1.0
    while alive(pid):
        s, n = spend(job_dir, pin, pout)
        if s - last >= 0.25:
            print(f"[{time.strftime('%H:%M:%S')}] {os.path.basename(job_dir)}: ~${s:.2f} after {n} trials (budget ${budget:.2f})", flush=True)
            last = s
        if s >= budget:
            print(f"[{time.strftime('%H:%M:%S')}] BUDGET EXCEEDED (${s:.2f} >= ${budget:.2f}): killing harbor pid {pid}", flush=True)
            open(os.path.join(job_dir, "BUDGET_EXCEEDED"), "w").write(f"{s:.4f}\n")
            os.kill(pid, signal.SIGTERM)
            time.sleep(30)
            if alive(pid):
                os.kill(pid, signal.SIGKILL)
            return
        time.sleep(30)


if __name__ == "__main__":
    main()
