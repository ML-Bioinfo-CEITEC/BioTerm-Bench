"""Run one Harbor job against a temporary Hugging Face Inference Endpoint.

Creates the endpoint, waits until it serves, runs `harbor run`, and ALWAYS deletes the
endpoint afterwards (also on errors/Ctrl-C), so GPUs are billed only while used.

usage (inside the controller pod; needs HF_TOKEN):
  python3 run_hf_model.py <model-key> <tasks-dir> <job-name> [-n 8] [-k 1]
"""

import argparse
import os
import subprocess
import sys
import time

from huggingface_hub import HfApi

VLLM = "vllm/vllm-openai:v0.29.0"
SGLANG_FLINT = "lmsysorg/sglang@sha256:7b6a35df9839fd593a94a1eaee82d7777f472225d9f3ad1f8a2e0cb2bd1785d0"  # v0.5.16-cu130
MISTRAL = ["--tokenizer_mode", "mistral", "--config_format", "mistral", "--load_format", "mistral"]
MODELS = {
    "qwen3-4b-instruct-2507": dict(repo="Qwen/Qwen3-4B-Instruct-2507", gpu="nvidia-a100", args=[]),
    "qwen3-8b": dict(
        repo="Qwen/Qwen3-8B", gpu="nvidia-a100",
        args=["--reasoning-parser", "qwen3", "--hf-overrides",
              '{"rope_scaling":{"rope_type":"yarn","factor":4.0,'
              '"original_max_position_embeddings":32768},"max_position_embeddings":131072}'],
    ),
    "qwen3-30b-a3b-thinking-2507": dict(
        repo="Qwen/Qwen3-30B-A3B-Thinking-2507-FP8", gpu="nvidia-a100",
        args=["--reasoning-parser", "deepseek_r1"],
    ),
    "devstral-small-2507": dict(repo="mistralai/Devstral-Small-2507", gpu="nvidia-a100", args=MISTRAL),
    "magistral-small-2509": dict(
        repo="mistralai/Magistral-Small-2509", gpu="nvidia-a100",
        args=MISTRAL + ["--reasoning-parser", "mistral"],
    ),
    # Official FP8 checkpoint: endpoint failed to start on A100 (2026-12-11 smoke), ran fine on H200 (Modal).
    "devstral-small-2-2512": dict(repo="mistralai/Devstral-Small-2-24B-Instruct-2512", gpu="nvidia-h200", args=[]),
    # ~55 GB bf16 incl. vision encoder: too little KV room for 128k on an A100 -> H200.
    "mistral-small-3.1-24b-2503": dict(repo="mistralai/Mistral-Small-3.1-24B-Instruct-2503", gpu="nvidia-h200",
                                       args=MISTRAL),
    # North Mini Code needs cohere_melody for its reasoning parser (not in the stock image);
    # untested on HF endpoints.
    # Gemma 4 12B-it (Google, May 2026): added 2026-12-13 to get a recent ~12B point (age vs size).
    "gemma-4-12b-it": dict(repo="google/gemma-4-12B-it", gpu="nvidia-a100", args=[]),
    # Small 2026 models (phase 5, 2026-12-13, experiment on age vs size; inclusion decided later):
    "gemma-4-e4b-it": dict(repo="google/gemma-4-E4B-it", gpu="nvidia-a100", args=[]),
    "qwen3.5-4b": dict(repo="Qwen/Qwen3.5-4B", gpu="nvidia-a100", args=["--reasoning-parser", "qwen3"]),
    "nemotron-3-nano-4b": dict(repo="nvidia/NVIDIA-Nemotron-3-Nano-4B-BF16", gpu="nvidia-a100", args=["--trust-remote-code"]),
    # Flint v1.1 (RecursiveSI, 40B-A2.5B): no vLLM support; the repo ships an SGLang 0.5.16 kit (H200/B300 only).
    # Generic container: install the kit at start-up (needs pypi/flashinfer/github), then serve_h200.sh.
    "flint-v1.1": dict(repo="RecursiveSI/flint-v1.1", gpu="nvidia-h200", args=[], served="flint", ready_s=3600,
                       image=SGLANG_FLINT,
                       command=["bash", "-c", "set -e; bash /repository/sglang/install.sh /repository/sglang && "
                                "MODEL=/repository PORT=8000 exec bash /repository/sglang/serve_h200.sh"]),
    "north-mini-code": dict(repo="CohereLabs/North-Mini-Code-1.0", gpu="nvidia-h200",
                            args=["--trust-remote-code"]),
}


GPU_USD_PER_HOUR = {"nvidia-a100": 2.5, "nvidia-h200": 5.0}


def endpoint_image(cfg):
    if cfg.get("image"):  # generic custom container with its own start command
        return dict(custom_image={"url": cfg["image"], "port": 8000, "healthRoute": "/health"},
                    container_command=cfg["command"])
    return dict(custom_image={"vLLM": {"url": VLLM, "port": 8000, "healthRoute": "/health"}},
                container_command=["vllm", "serve", "--served-model-name", cfg["repo"],
                                   "--max-model-len", "131072", "--enable-prefix-caching",
                                   "--gpu-memory-utilization", "0.90", "--host", "0.0.0.0",
                                   "--port", "8000", *cfg["args"]])


def smoke(ep_url, served, token):
    import json
    import urllib.request
    body = json.dumps({"model": served, "max_tokens": 2048,
                       "messages": [{"role": "user", "content": "Reply with a JSON object {\"ok\": true} and nothing else."}]})
    req = urllib.request.Request(ep_url + "/v1/chat/completions", data=body.encode(),
                                 headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    t = time.time()
    out = json.load(urllib.request.urlopen(req, timeout=600))
    msg = out["choices"][0]["message"]
    log(f"SMOKE ok in {time.time()-t:.0f}s: content={str(msg.get('content'))[:200]!r} "
        f"reasoning={len(str(msg.get('reasoning_content') or ''))} chars usage={out.get('usage')}")


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("key", choices=sorted(MODELS))
    ap.add_argument("tasks")
    ap.add_argument("job_name")
    ap.add_argument("-n", type=int, default=8)
    ap.add_argument("-k", type=int, default=1)
    ap.add_argument("--jobs-dir", default="/work/jobs")
    ap.add_argument("--max-hours", type=float, default=None,
                    help="wall-clock cap for the harbor run; default: --budget-usd / GPU price")
    ap.add_argument("--budget-usd", type=float, default=5.0,
                    help="GPU budget for this model; converted to hours with the GPU's hourly price")
    ap.add_argument("--smoke", action="store_true", help="start the endpoint, send one chat request, delete it")
    ap.add_argument("--resume-errors", action="store_true",
                    help="resume an existing job: re-run only its RuntimeError trials on a fresh endpoint")
    ap.add_argument("--pod-ready", type=int, default=900, help="seconds to wait for a task pod")
    ap.add_argument("--max-tokens", type=int, default=32768, help="max output tokens per LLM call")
    a = ap.parse_args()

    cfg = MODELS[a.key]
    if a.max_hours is None:
        a.max_hours = round(a.budget_usd / GPU_USD_PER_HOUR[cfg["gpu"]], 2)
    # HF endpoint names: 4-96 chars of [a-z0-9-], starting and ending alphanumeric.
    import re
    name = re.sub(r"[^a-z0-9-]+", "-", ("bt-" + a.key).lower())[:32].strip("-")
    api = HfApi(token=os.environ["HF_TOKEN"])
    for ep in api.list_inference_endpoints():
        if ep.name == name:
            log(f"deleting leftover endpoint {name}")
            api.delete_inference_endpoint(name)
            time.sleep(10)
    log(f"creating endpoint {name} ({cfg['repo']} on {cfg['gpu']})")
    ep = api.create_inference_endpoint(
        name, repository=cfg["repo"], framework="pytorch", task="text-generation",
        accelerator="gpu", region="us", instance_type=cfg["gpu"], instance_size="x1",
        min_replica=1, max_replica=1, type="authenticated",
        **endpoint_image(cfg),
    )
    rc = 1
    try:
        t0 = time.time()
        while True:
            ep = api.get_inference_endpoint(name)
            if ep.status == "running":
                break
            if ep.status == "failed" or time.time() - t0 > cfg.get("ready_s", 1800):
                log(f"endpoint not running: status={ep.status}")
                return 2
            time.sleep(15)
        log(f"endpoint running after {time.time()-t0:.0f}s: {ep.url}")
        if a.smoke:
            smoke(ep.url, cfg.get("served", cfg["repo"]), os.environ["HF_TOKEN"])
            return 0
        env = dict(os.environ, OPENAI_API_KEY=os.environ["HF_TOKEN"])
        cmd = ["harbor", "run", "--path", a.tasks, "--agent", "terminus-2",
               "-m", f"openai/{cfg.get('served', cfg['repo'])}", "--ak", f"api_base={ep.url}/v1",
               "--ak", 'llm_call_kwargs={"max_tokens": %d}' % a.max_tokens,
               "--env", "harbor_k8s_env:CeritKubernetesEnvironment",
               "--ek", "image_registry=ghcr.io/simecek", "--ek", f"pod_ready_timeout_sec={a.pod_ready}",
               "-n", str(a.n), "-k", str(a.k), "--job-name", a.job_name, "-o", a.jobs_dir]
        log("running: " + " ".join(cmd) + f"  (wall-clock cap {a.max_hours:.2f} h)")
        if a.resume_errors:
            import json
            cfg_path = os.path.join(a.jobs_dir, a.job_name, "config.json")
            jc = json.load(open(cfg_path))
            jc["agents"][0].setdefault("kwargs", {})["api_base"] = f"{ep.url}/v1"
            json.dump(jc, open(cfg_path, "w"), indent=4)
            cmd = ["harbor", "job", "resume", "-p", os.path.join(a.jobs_dir, a.job_name), "-f", "RuntimeError", "-f", "EnvironmentStartTimeoutError", "-f", "RateLimitError"]
            log("resume mode: api_base rewritten; running: " + " ".join(cmd))
        proc = subprocess.Popen(cmd, env=env)
        try:
            rc = proc.wait(timeout=a.max_hours * 3600)
        except subprocess.TimeoutExpired:
            log(f"BUDGET: wall-clock cap {a.max_hours:.2f} h reached, stopping harbor")
            open(os.path.join(a.jobs_dir, a.job_name, "BUDGET_EXCEEDED"), "w").write(f"{a.max_hours} h\n")
            proc.terminate()
            try:
                rc = proc.wait(timeout=60)
            except subprocess.TimeoutExpired:
                proc.kill()
                rc = -9
        log(f"harbor exit code {rc}")
    finally:
        try:
            api.delete_inference_endpoint(name)
            log(f"endpoint {name} deleted")
        except Exception as e:  # noqa: BLE001
            log(f"WARNING: could not delete endpoint {name}: {e}")
    return rc


if __name__ == "__main__":
    sys.exit(main())
