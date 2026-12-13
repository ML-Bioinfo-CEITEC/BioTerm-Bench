"""Smoke-test an older-model endpoint: wait for readiness, then one chat call.

usage: python smoke.py <base_url_without_/v1> <served_model_name>
Reads the bearer token from the MY_TOKEN environment variable.
"""
import json, os, sys, time, urllib.request

base, model = sys.argv[1].rstrip("/"), sys.argv[2]
tok = os.environ["MY_TOKEN"]
H = {"Authorization": f"Bearer {tok}", "Content-Type": "application/json"}

t0 = time.time()
while True:
    try:
        with urllib.request.urlopen(urllib.request.Request(base + "/v1/models", headers=H), timeout=30) as r:
            print(f"ready after {time.time()-t0:.0f}s:", json.load(r)["data"][0]["id"], flush=True)
            break
    except Exception as e:
        if time.time() - t0 > 1800:
            sys.exit(f"not ready after 30 min: {e}")
        time.sleep(15)

prompt = ('You are a terminal agent. Reply ONLY with JSON {"analysis": str, "plan": str, '
          '"commands": [{"keystrokes": str, "duration": float}], "task_complete": bool}. '
          "Task: count the reads in /app/data/reads.fastq.gz.")
body = json.dumps({"model": model, "messages": [{"role": "user", "content": prompt}],
                   "max_tokens": 4096, "temperature": 0.6}).encode()
t1 = time.time()
with urllib.request.urlopen(urllib.request.Request(base + "/v1/chat/completions", data=body, headers=H), timeout=600) as r:
    d = json.load(r)
dt = time.time() - t1
msg = d["choices"][0]["message"]; u = d.get("usage", {})
print(f"completion_tokens={u.get('completion_tokens')} in {dt:.1f}s -> {u.get('completion_tokens', 0)/dt:.0f} tok/s")
print("reasoning chars:", len(msg.get("reasoning_content") or msg.get("reasoning") or ""))
print("content:", (msg.get("content") or "")[:400])
