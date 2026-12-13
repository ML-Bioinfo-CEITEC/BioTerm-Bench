"""Older open models (2025 to mid-2026) served on Modal via vLLM, one app per model.

Pick the model with MODEL_KEY=<key> (see MODELS below):

  cd scripts/modal
  export MODAL_PROFILE=<your-profile>   # environment defaults to `main`
  MODEL_KEY=qwen3-8b modal run serve.py::download_model
  MODEL_KEY=qwen3-8b modal deploy serve.py

or use scripts/modal/deploy_all.sh, which also creates the auth secret.
Set MODAL_ENVIRONMENT to deploy into an environment other than `main`. Downloads need a
`huggingface-secret` in environment HF_SECRET_ENVIRONMENT (default `main`).

App name: <user>-<key> (for example petr-qwen3-8b). Endpoint (OpenAI-compatible):
  https://<workspace>--<user>-<key>-serve.modal.run/v1
Long names are shortened by Modal; deploy prints the real URL.
Auth: Bearer token from the secret <user>-serving-token (SERVING_API_KEY).
Served model name = the Hugging Face repo id.

Weights live in the named *-hf-cache volumes and survive app stops. Every app scales to
zero after 10 idle minutes; stop all apps with scripts/modal/stop_all.sh.
"""

import os
import re
import subprocess

import modal

MODELS = {
    "qwen3-8b": dict(  # Apr 2025, hybrid thinking (on by default)
        repo="Qwen/Qwen3-8B",
        hf_volume="qwen3-8b-hf-cache",
        gpu="H100",
        max_len=131072,
        args=[
            "--reasoning-parser", "qwen3",
            "--hf-overrides",
            '{"rope_scaling":{"rope_type":"yarn","factor":4.0,'
            '"original_max_position_embeddings":32768},'
            '"max_position_embeddings":131072}',
        ],
    ),
    "qwen3-4b-instruct-2507": dict(  # Aug 2025, non-thinking
        repo="Qwen/Qwen3-4B-Instruct-2507",
        hf_volume="qwen3-4b-instruct-2507-hf-cache",
        gpu="H100",
        max_len=131072,
        args=[],
    ),
    "qwen3-30b-a3b-thinking-2507": dict(  # Jul 2025, thinking-only, official FP8
        repo="Qwen/Qwen3-30B-A3B-Thinking-2507-FP8",
        hf_volume="qwen3-30b-a3b-thinking-2507-fp8-hf-cache",
        gpu="H100",
        max_len=131072,
        args=["--reasoning-parser", "deepseek_r1"],
    ),
    "nemotron-nano-9b-v2": dict(  # Aug 2025, hybrid Mamba
        # KNOWN ISSUE: vLLM's deepseek_r1 reasoning parser refuses to start because this
        # tokenizer has no <think> special token. Needs a string-based parser plugin.
        repo="nvidia/NVIDIA-Nemotron-Nano-9B-v2",
        hf_volume="nemotron-nano-9b-v2-hf-cache",
        gpu="H100",
        max_len=131072,
        args=[
            "--trust-remote-code",
            "--mamba_ssm_cache_dtype", "float32",
            "--max-num-seqs", "64",
            "--reasoning-parser", "deepseek_r1",
        ],
    ),
    "devstral-small-2507": dict(  # Jul 2025, agentic coding, non-reasoning
        repo="mistralai/Devstral-Small-2507",
        hf_volume="devstral-small-2507-hf-cache",
        gpu="H200",
        max_len=131072,
        args=["--tokenizer_mode", "mistral", "--config_format", "mistral", "--load_format", "mistral"],
    ),
    "magistral-small-2509": dict(  # Sep 2025; reasoning needs Mistral's system prompt
        repo="mistralai/Magistral-Small-2509",
        hf_volume="magistral-small-2509-hf-cache",
        gpu="H200",
        max_len=131072,
        args=[
            "--tokenizer_mode", "mistral", "--config_format", "mistral", "--load_format", "mistral",
            "--reasoning-parser", "mistral",
        ],
    ),
    "devstral-small-2-2512": dict(  # Dec 2025, agentic coding, official FP8
        repo="mistralai/Devstral-Small-2-24B-Instruct-2512",
        hf_volume="devstral-small-2-24b-2512-hf-cache",
        gpu="H200",
        max_len=131072,
        args=[],
    ),
    "north-mini-code": dict(  # Jun 2026, Cohere 30B-A3B (smoke-tested on vLLM v0.27.1)
        repo="CohereLabs/North-Mini-Code-1.0",
        hf_volume="north-mini-code-hf-cache",
        gpu="B200",
        max_len=131072,
        args=["--trust-remote-code", "--reasoning-parser", "cohere_command4"],
        cohere=True,
    ),
}


def _user_slug() -> str:
    user = os.environ.get("USER", "user")
    return re.sub(r"[^a-z0-9]+", "-", user.lower()).strip("-") or "user"


KEY = os.environ.get("MODEL_KEY", "qwen3-8b")
if KEY not in MODELS:
    raise ValueError(f"MODEL_KEY={KEY!r}; choose one of {sorted(MODELS)}")
CFG = MODELS[KEY]
REPO = CFG["repo"]
APP_NAME = f"{_user_slug()}-{KEY}"
MODAL_ENVIRONMENT = os.environ.get("MODAL_ENVIRONMENT", "main")
API_KEY_SECRET_NAME = f"{_user_slug()}-serving-token"
HF_SECRET_ENVIRONMENT = os.environ.get("HF_SECRET_ENVIRONMENT", "main")
MINUTES = 60
VLLM_PORT = 8000
CACHE_DIR = "/cache"
FLAT_MODEL_DIR = f"/cache/flat/{REPO.split('/')[-1]}"
VLLM_IMAGE = "vllm/vllm-openai:v0.27.1" if CFG.get("cohere") else "vllm/vllm-openai:v0.29.0"

hf_cache = modal.Volume.from_name(CFG["hf_volume"], create_if_missing=True)
vllm_cache = modal.Volume.from_name(f"{APP_NAME}-vllm-cache", create_if_missing=True)

image = modal.Image.from_registry(VLLM_IMAGE, add_python="3.12").entrypoint([])
if CFG.get("cohere"):
    # cohere_melody is required by the cohere_command4 reasoning parser. Tool calling is
    # not enabled (Terminus-2 parses JSON from the text), so no tool-grammar patch is needed.
    image = image.run_commands(
        "/usr/local/bin/python -m pip install "
        "--target /usr/local/lib/python3.12/dist-packages 'cohere_melody>=0.9.0'",
        "/usr/bin/python3 -c 'import cohere_melody'",
    )
image = image.env(
    {
        "HF_HOME": CACHE_DIR,
        "MODEL_KEY": KEY,
        "HF_XET_HIGH_PERFORMANCE": "1",
        "VLLM_CACHE_ROOT": "/root/.cache/vllm",
    }
)

download_image = (
    modal.Image.debian_slim(python_version="3.12")
    .pip_install("huggingface_hub>=0.27", "hf_xet>=1.0")
    .env({"HF_HOME": CACHE_DIR, "MODEL_KEY": KEY, "HF_XET_HIGH_PERFORMANCE": "1"})
)

app = modal.App(APP_NAME, image=image)


@app.function(
    image=download_image,
    volumes={CACHE_DIR: hf_cache},
    secrets=[modal.Secret.from_name("huggingface-secret", environment_name=HF_SECRET_ENVIRONMENT)],
    cpu=4,
    memory=32 * 1024,
    timeout=3 * MINUTES * 60,
)
def download_model():
    from huggingface_hub import snapshot_download

    if os.path.isfile(f"{FLAT_MODEL_DIR}/config.json") or os.path.isfile(f"{FLAT_MODEL_DIR}/params.json"):
        print(f"Already present: {FLAT_MODEL_DIR}")
        return
    snapshot_download(
        repo_id=REPO,
        local_dir=FLAT_MODEL_DIR,
        max_workers=8,
        ignore_patterns=["assets/*", "*.png"],
    )
    hf_cache.commit()
    print(f"Downloaded {REPO} -> {FLAT_MODEL_DIR}")


@app.function(
    gpu=f"{CFG['gpu']}:1",
    volumes={CACHE_DIR: hf_cache, "/root/.cache/vllm": vllm_cache},
    secrets=[
        modal.Secret.from_dict({"HF_HUB_OFFLINE": "1"}),
        modal.Secret.from_name(API_KEY_SECRET_NAME),
    ],
    timeout=24 * MINUTES * 60,
    min_containers=0,
    max_containers=1,
    scaledown_window=10 * MINUTES,
)
@modal.concurrent(max_inputs=64)
@modal.web_server(port=VLLM_PORT, startup_timeout=30 * MINUTES)
def serve():
    if not os.path.isdir(FLAT_MODEL_DIR):
        raise RuntimeError(f"{FLAT_MODEL_DIR} missing; run ::download_model first")
    cmd = [
        "vllm", "serve", FLAT_MODEL_DIR,
        "--served-model-name", REPO,
        "--max-model-len", str(CFG["max_len"]),
        "--enable-prefix-caching",
        "--gpu-memory-utilization", "0.90",
        "--host", "0.0.0.0",
        "--port", str(VLLM_PORT),
        *CFG["args"],
    ]
    print(*cmd)
    subprocess.Popen(cmd + ["--api-key", os.environ["SERVING_API_KEY"]])
