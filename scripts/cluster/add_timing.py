"""Add a `timing` block to agent_result.metadata, matching TimedTerminus2's December output.

The December runs (results_per_model/kuba-*, or-*) used Anička's TimedTerminus2 agent, which
recorded llm/tool time per episode. Stock terminus-2 does not, but the same numbers can be
reconstructed from what it does record:
  llm_ms per episode      = agent_result.metadata.api_request_times_msec[i]
  tool_ms per episode     = (timestamp of next agent step - this step) - next llm_ms
                            (the last episode ends at agent_execution.finished_at)
  n_commands, requested_wait_sec = the bash_command tool calls and their `duration`
The block gets "reconstructed": true. Trials that already have `timing` are left untouched.

usage: python3 add_timing.py <job-dir> [<job-dir> ...]
"""
import glob
import json
import os
import sys
from datetime import datetime


def ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def timing_for(trial_dir, force=False):
    r = json.load(open(os.path.join(trial_dir, "result.json")))
    ar = r.get("agent_result") or {}
    md = ar.get("metadata") or {}
    if ("timing" in md and not force) or not os.path.exists(os.path.join(trial_dir, "agent", "trajectory.json")):
        return None, r
    api = md.get("api_request_times_msec") or []
    steps = [s for s in json.load(open(os.path.join(trial_dir, "agent", "trajectory.json")))["steps"]
             if s.get("source") == "agent"]
    ex = r.get("agent_execution") or {}
    end = ts(ex["finished_at"]) if ex.get("finished_at") else None
    episodes = []
    for i, s in enumerate(steps):
        llm = api[i] if i < len(api) else None
        calls = [c for c in (s.get("tool_calls") or []) if c.get("function_name") == "bash_command"]
        wait = sum(float((c.get("arguments") or {}).get("duration") or 0) for c in calls)
        if i + 1 < len(steps):
            nxt_llm = api[i + 1] if i + 1 < len(api) else 0
            gap = (ts(steps[i + 1]["timestamp"]) - ts(s["timestamp"])).total_seconds() * 1000 - nxt_llm
        else:
            gap = (end - ts(s["timestamp"])).total_seconds() * 1000 if end else None
        episodes.append({"llm_ms": round(llm, 1) if llm is not None else None,
                         "tool_ms": round(max(gap, 0.0), 1) if gap is not None else None,
                         "n_commands": len(calls), "requested_wait_sec": round(wait, 1)})
    wall = (end - ts(ex["started_at"])).total_seconds() if end and ex.get("started_at") else None
    llm_sec = sum(api) / 1000
    tool_sec = sum(e["tool_ms"] or 0 for e in episodes) / 1000
    t = {"llm_sec": round(llm_sec, 3), "tool_sec": round(tool_sec, 3),
         "tool_requested_wait_sec": round(sum(e["requested_wait_sec"] for e in episodes), 1),
         "agent_wall_sec": round(wall, 3) if wall else None,
         "other_sec": round(wall - llm_sec - tool_sec, 3) if wall else None,
         "llm_fraction": round(llm_sec / wall, 4) if wall else None,
         "tool_fraction": round(tool_sec / wall, 4) if wall else None,
         "n_llm_requests": len(api), "n_tool_batches": sum(1 for e in episodes if e["n_commands"]),
         "episodes": episodes, "reconstructed": True}
    return t, r


def main():
    n = 0
    for job in sys.argv[1:]:
        for f in glob.glob(os.path.join(job, "*", "result.json")):
            t, r = timing_for(os.path.dirname(f))
            if t is None:
                continue
            r.setdefault("agent_result", {}).setdefault("metadata", {})["timing"] = t
            json.dump(r, open(f, "w"), indent=4)
            n += 1
    print(f"added timing to {n} trials")


if __name__ == "__main__":
    main()
