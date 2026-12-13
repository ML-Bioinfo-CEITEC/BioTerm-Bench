"""One line per Harbor job: trials, rewards, errors, tokens, estimated cost.

usage (in the controller pod): python3 /work/cluster/summarize.py [job-name-substring]
"""
import collections
import glob
import json
import os
import sys

pat = sys.argv[1] if len(sys.argv) > 1 else ""
for jd in sorted(glob.glob("/work/jobs/*/")):
    name = os.path.basename(jd.rstrip("/"))
    if pat not in name:
        continue
    rewards, exc = [], collections.Counter()
    tin = tout = cost = 0
    for f in glob.glob(jd + "*/result.json"):
        r = json.load(open(f))
        e = (r.get("exception_info") or {}).get("exception_type")
        if e:
            exc[e] += 1
        rw = ((r.get("verifier_result") or {}).get("rewards") or {}).get("reward")
        if rw is not None:
            rewards.append(rw)
        a = r.get("agent_result") or {}
        tin += a.get("n_input_tokens") or 0
        tout += a.get("n_output_tokens") or 0
        cost += a.get("cost_usd") or 0
    flag = " BUDGET_EXCEEDED" if os.path.exists(jd + "BUDGET_EXCEEDED") else ""
    mean = f"{sum(rewards)/len(rewards):.2f}" if rewards else "  - "
    print(f"{name:72s} scored={len(rewards):2d} pass={int(sum(rewards)):2d} mean={mean} "
          f"in={tin/1e3:7.0f}k out={tout/1e3:6.0f}k cost=${cost:.3f} {dict(exc)}{flag}")
