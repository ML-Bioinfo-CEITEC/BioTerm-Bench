# Model panel candidates for the progress-over-time story (2026-12-11)

Sources: the OpenRouter catalogue (`/api/v1/models`, `/api/v1/models/<id>/endpoints`)
and the Hugging Face model API, both queried on 2026-12-11. Filter: open weights,
text output, about 40B total parameters or less. A few slightly larger MoE models are
listed separately.

- **Date** for OpenRouter models is the date the model was listed on OpenRouter; for
  self-hosted models it is the Hugging Face repo creation date. Both are proxies for the
  release date. Check against the vendor announcement before using them on a figure axis.
- **Pin** is the suggested provider: live in the last 30 min, context of at least 128k,
  highest precision available. Use `provider.order=[pin]` with `allow_fallbacks=false`
  and record the provider and quantisation.
- **Aug k=1** is the single-attempt mean reward from the August v1 panel (`jobs/v1-*`).
  "partial" means the job stalled before 50 tasks. **Decision 2026-12-11: August data is
  not used in the paper**; the column is kept only as a hint about which models are weak.
- **Done** means the model is already in `results_per_model/` (December, k=4).

## A. OpenRouter, up to ~40B: main panel

| date | OpenRouter id | vendor | params (total / active) | pin (quant, ctx) | Aug k=1 |
|---|---|---|---|---|---|
| 2025-03-12 | `google/gemma-3-27b-it` | Google | 27B dense | DeepInfra (fp8, 131k) | – |
| 2025-04-28 | `qwen/qwen3-32b` | Alibaba | 32B dense | **only 40k live today** (DeepInfra fp8); SiliconFlow 131k was up earlier the same day | 0.23 partial |
| 2025-06-20 | `mistralai/mistral-small-3.2-24b-instruct` | Mistral | 24B dense | DeepInfra (fp8, 128k) | 0.29 partial |
| 2025-07-29 | `qwen/qwen3-30b-a3b-instruct-2507` | Alibaba | 30B / 3B | SiliconFlow or Nebius (fp8, 262k) | – |
| 2025-07-31 | `qwen/qwen3-coder-30b-a3b-instruct` | Alibaba | 30B / 3B | SiliconFlow (fp8, 262k) | – |
| 2025-08-05 | `openai/gpt-oss-20b` | OpenAI | 21B / 3.6B | DeepInfra (bf16, 131k) | 0.16 |
| 2025-12-02 | `mistralai/ministral-14b-2512` | Mistral | 14B dense | Mistral (262k) | 0.20 |
| 2025-12-02 | `mistralai/ministral-8b-2512` | Mistral | 8B dense | Mistral (262k) | 0.15 partial |
| 2025-12-14 | `nvidia/nemotron-3-nano-30b-a3b` | NVIDIA | 30B / 3B | Nebius (fp8, 262k) | – |
| 2026-01-19 | `z-ai/glm-4.7-flash` | Z.ai | 31B / ~3B | Cloudflare (131k) | – |
| 2026-02-25 | `qwen/qwen3.5-27b` | Alibaba | 27B dense | SiliconFlow or DeepInfra (fp8, 262k) | – |
| 2026-02-25 | `qwen/qwen3.5-35b-a3b` | Alibaba | 35B / 3B | Parasail (fp8, 262k) | 0.82 |
| 2026-03-10 | `qwen/qwen3.5-9b` | Alibaba | 9B dense | DeepInfra or PrimeIntellect (bf16, 262k) | 0.62 partial |
| 2026-04-02 | `google/gemma-4-31b-it` | Google | 31B dense | SiliconFlow (fp8, 262k) | 0.82 |
| 2026-04-03 | `google/gemma-4-26b-a4b-it` | Google | 26B / 4B | SiliconFlow (fp8, 262k) | 0.86 |
| 2026-04-27 | `qwen/qwen3.6-27b` | Alibaba | 27B dense | DeepInfra (fp8, 262k) | – |
| 2026-04-27 | `qwen/qwen3.6-35b-a3b` | Alibaba | 35B / 3B | PrimeIntellect (fp8, 262k) | 0.82 |
| 2026-08-09 | `meta/muse-glimmer-30b` | Meta | 30B dense | **done** | 0.98 |
| 2026-08-11 | `nvidia/nemotron-3.5-lightning` | NVIDIA | 30B / 3B | CoreWeave (bf16, 262k) | 0.80 |
| 2026-08-14 | `qwen/qwen3.8-27b` | Alibaba | 27B dense | **done** | 0.94 |
| 2026-08-31 | `ibm-granite/granite-4.2-8b` | IBM | 8B dense | CoreWeave (bf16, 131k) | – |
| 2026-11-21 | `thinkingmachines/inkling-2-mini` | Thinking Machines | 26.4B / 3.4B | **done** | – |
| 2026-11-21 | `radixark/daisyrose-27b` | RadixArk | 27B (RL fine-tune of Qwen3.8-27B) | DeepInfra (fp8, 262k) | – |
| 2026-12-04 | `qwen/qwen4-35b-a3b` | Alibaba | 35B / 3B | **done** | – |

## B. OpenRouter, slightly over 40B (MoE that fits a 64–128 GB machine at 4-bit)

| date | OpenRouter id | vendor | params | pin | why |
|---|---|---|---|---|---|
| 2025-07-25 | `z-ai/glm-4.5-air` | Z.ai | 106B / 12B | Z.ai (fp8, 131k) | summer 2025; Aug 0.57 on 7 tasks only |
| 2025-09-11 | `qwen/qwen3-next-80b-a3b-instruct` | Alibaba | 80B / 3B | Parasail or DeepInfra (fp8, 262k) | **fills the Sep 2025 gap** |
| 2026-02-04 | `qwen/qwen3-coder-next` | Alibaba | 80B / 3B | Parasail (bf16, 262k) | coding line |
| 2026-11-04 | `ricursiveai/ripple-65b-preview` | Ricursive AI | 65B dense | Together (131k) | new vendor; dense 65B is not consumer-class |

## C. Self-host from Hugging Face (not on OpenRouter): more vendors, fills the 2025 gap

These need vLLM (or similar) on the CERIT cluster. They are also the natural first
"consumer GPU" data points: everything here fits a 24–48 GB GPU at 4–8 bit.

| HF date | Hugging Face id | vendor | params | licence | note |
|---|---|---|---|---|---|
| 2025-04-27 | `Qwen/Qwen3-8B` | Alibaba | 8.2B | Apache-2.0 | small-model point |
| 2025-06-28 | `baidu/ERNIE-4.5-21B-A3B-PT` | Baidu | 21.9B / 3B | Apache-2.0 | new vendor |
| 2025-07-04 | `mistralai/Devstral-Small-2507` | Mistral | 23.6B | Apache-2.0 | agentic coding, summer 2025 |
| 2025-07-11 | `LGAI-EXAONE/EXAONE-4.0-32B` | LG AI | 32B | custom (non-commercial) | new vendor; check licence |
| 2025-07-29 | `Qwen/Qwen3-30B-A3B-Thinking-2507` | Alibaba | 30.5B / 3B | Apache-2.0 | reasoning twin of the Instruct-2507 |
| 2025-08-05 | `Qwen/Qwen3-4B-Instruct-2507` | Alibaba | 4B | Apache-2.0 | laptop-class point |
| 2025-08-12 | `nvidia/NVIDIA-Nemotron-Nano-9B-v2` | NVIDIA | 8.9B | NVIDIA open | stalled on OpenRouter in Aug |
| 2025-08-20 | `ByteDance-Seed/Seed-OSS-36B-Instruct` | ByteDance | 36.2B | Apache-2.0 | new vendor, summer 2025 |
| 2025-09-12 | `mistralai/Magistral-Small-2509` | Mistral | 24B | Apache-2.0 | reasoning, Sep 2025 |
| 2025-09-16 | `ibm-granite/granite-4.0-h-small` | IBM | 32.2B / 9B | Apache-2.0 | IBM lineage with granite-4.2-8b |
| 2025-09-24 | `ServiceNow-AI/Apriel-1.5-15b-Thinker` | ServiceNow | 14.9B | MIT | new vendor |
| 2025-11-19 | `allenai/Olmo-3-32B-Think` | AllenAI | 32.2B | Apache-2.0 | fully open data and training |
| 2025-11-28 | `mistralai/Devstral-Small-2-24B-Instruct-2512` | Mistral | 24B | Apache-2.0 | Devstral lineage |
| 2026-06-05 | `CohereLabs/North-Mini-Code-1.0` | Cohere | 30.5B / 3B | Apache-2.0 | **"North Mini"**; built for terminal and agentic coding |

Not run here: `microsoft/Phi-4-reasoning-plus` (Apr 2025, 14.7B, MIT) has a 32k context, so it is
borderline; `swiss-ai/Apertus-8B-Instruct-2509` and `google/gemma-3n-E4B-it` are very small
and very likely near zero.

## Meta "Muse"

Only two Muse models are open weights: `meta/muse-glimmer-30b` (done) and
`meta/muse-spark-open` (816B / 42B, far too large). `meta/muse-ember` (Nov 2026) and
`meta/muse-ember-1.1:free` are small but **closed** (`is_open_weight=false`). They could
serve as a closed-model reference only; they do not fit the run-it-locally story.

## Cohere

Nothing open and under 40B from Cohere on OpenRouter is live: `cohere/command-r7b-12-2024`
has 0 live endpoints, `cohere/command-a` is 111B, and `cohere/command-a-plus` is 219B.
North Mini Code 1.0 is on Hugging Face only (section C). The August e-INFRA panel also
has `command-a` (111B, scored 0.80).

## Skip (and why)

- `qwen/qwen3-14b`, `qwen/qwen3-30b-a3b` (Apr 2025): 40k context on every provider.
- `qwen/qwen3-vl-8b-instruct`, `qwen/qwen3-vl-30b-a3b-instruct`: vision variants; little live capacity.
- `liquid/lfm-2.5-24b-a2b`, `rekaai/reka-flash-3`, `cohere/command-r7b-12-2024`: 0 live endpoints today.
- `microsoft/phi-4`, `mistral-small-24b-instruct-2501`, `qwen-2.5-coder-32b`: 16k–32k context.
- `upstage/solar-mini-4-5` (34B / 3B), `kt/midm-k-3.0-pro`: closed weights.
- `tencent/hy4-flash` (220B), `minimax/minimax-m3.1-flash` (220B), `inclusionai/ling-3.2-air` (128B): too large.
- `tencent/hy-mt2-*`: translation-only models.

## Protocol notes before running

1. Pin the provider and record quantisation; the same weights are served from fp4 to bf16.
2. Require a context of at least 128k; several 2025 models are 40k on some providers.
3. Record the reasoning mode (Qwen3 hybrid, Granite, GLM Flash, Magistral, Olmo Think).
4. The agent timeout must match December: 600 s for v1 tasks, 1200 s for the two extra
   tasks. The August jobs used 900–1800 s.
5. Cost: December OpenRouter runs cost $0.5–5.7 per model at k=4. Expect ~$3–15 per
   model here, roughly $100–250 for sections A and B together.
6. Smoke-test single-provider models first (Ministral, Nemotron 3 Nano, GLM-4.7-Flash,
   Granite, DaisyRose, Qwen3-Coder-Next).

## Run order by OpenRouter traffic (snapshot 2026-12-11)

Requests and tokens summed over 2026-12-04..2026-12-11 from
`/api/frontend/v1/public/stats/model-activity`. Providers counted with context >= 128k.
Uptime is the best 24 h uptime among those providers. One k=4 run of 52 tasks is about
4k requests and ~30M tokens per model.

| # | OpenRouter id | requests/wk | tokens/wk | providers | best 24 h uptime |
|---|---|---|---|---|---|
| 1 | `openai/gpt-oss-20b` | 416M | 142B | 10 | 100% |
| 2 | `google/gemma-4-26b-a4b-it` | 204M | 498B | 13 | 100% |
| 3 | `google/gemma-4-31b-it` | 156M | 689B | 19 | 100% |
| 4 | `qwen/qwen3.6-35b-a3b` | 40M | 332B | 10 | 100% |
| 5 | `qwen/qwen3-32b` | 16M | 25B | 1 (SiliconFlow; down at snapshot) | 98.7% |
| 6 | `qwen/qwen3.5-9b` | 15M | 67B | 9 | 100% |
| 7 | `google/gemma-3-27b-it` | 11M | 20B | 4 | 100% |
| 8 | `mistralai/mistral-small-3.2-24b-instruct` | 11M | 23B | 4 | 100% |
| 9 | `qwen/qwen3-30b-a3b-instruct-2507` | 9.4M | 18B | 2 | 100% |
| 10 | `qwen/qwen3.5-35b-a3b` | 7.5M | 31B | 5 | 100% |
| 11 | `nvidia/nemotron-3.5-lightning` | 2.9M | 43B | 5 | 100% |
| 12 | `qwen/qwen3-next-80b-a3b-instruct` | 2.8M | 8.6B | 4 | 100% |
| 13 | `z-ai/glm-4.7-flash` | 2.3M | 18B | 1 | 100% |
| 14 | `qwen/qwen3.6-27b` | 2.2M | 20B | 7 | 100% |
| 15 | `qwen/qwen3.5-27b` | 2.1M | 11B | 6 | 100% |
| 16 | `qwen/qwen3-coder-30b-a3b-instruct` | 2.0M | 11B | 2 | 100% |
| 17 | `mistralai/ministral-8b-2512` | 2.0M | 4.8B | 1 | 100% |
| 18 | `z-ai/glm-4.5-air` | 1.8M | 4.1B | 2 | 99.9% |
| 19 | `mistralai/ministral-14b-2512` | 1.4M | 3.8B | 1 | 100% |
| 20 | `qwen/qwen3-coder-next` | 1.0M | 35B | 1 | 100% |
| 21 | `nvidia/nemotron-3-nano-30b-a3b` | 0.73M | 6.7B | 1 | 99.9% |
| 22 | `ibm-granite/granite-4.2-8b` | 0.70M | 3.8B | 1 | 99.9% |
| 23 | `radixark/daisyrose-27b` | 80k | 1.2B | 1 | 100% |
| 24 | `ricursiveai/ripple-65b-preview` | 49k | 0.14B | 1 | 100% |

## Cost and time estimates (2026-12-11)

Calibration: the litellm cost recorded in the December OpenRouter trials sums to $12.44,
against $12.65 actually billed, so the recorded costs are within ~2%. Measured per trial:
54–83k input tokens (16–76% cached) and 6.6–15k output tokens. One k=4 job (52 tasks)
cost $1.0–6.5.

**OpenRouter, 24 models, k=4.** Assumes 80k input per trial at 50% cache, 6k output for
non-reasoning and 12k for reasoning models, at the median price of the live providers.
- Total: **about $80** (range $45–160). The most expensive are Qwen3.6-27B (~$13),
  Qwen3.5-27B (~$9) and DaisyRose (~$6); most models are $1–4.
- Time: December OpenRouter jobs took 5.8–8 h of trial time each when run one trial at a
  time. With 8 models in parallel, 24 models are 3 waves: **about 1 day** (range 12–45 h).
  Allowing 2 concurrent trials per model halves this.

**Self-hosted (Hugging Face weights), 16 models, k=4, one GPU per model.**
Rough single-stream vLLM decode speeds on an A100/H100-class GPU: about 120–200 tok/s for
~3B-active MoE models, 80–150 for 4–9B dense, 40–60 for 21–24B dense, and 25–40 for
32–36B dense. A trial costs (output tokens / speed) + ~1 min of commands.
- Dense 32–36B thinking models (Olmo-3-32B-Think, Seed-OSS-36B, EXAONE-4.0-32B) need
  ~8 min per trial, so they run close to the 10 min timeout and take ~28 h for k=4 one
  trial at a time. With 4 concurrent trials per model (vLLM batches these at little
  per-stream cost) this drops to ~7–10 h.
- MoE and small models: ~3–5 h for k=4 with 4 concurrent trials.
- Total about **100 GPU-hours**; with 8 GPUs in parallel, 2 waves, **about 12–24 h**.
- Price: zero cash on academic cluster GPUs. If rented, assume roughly $2–3 per
  H100-hour on GPU clouds (more on managed endpoints), so **~$200–300**. Check current
  prices before committing.

## Hugging Face Inference Providers check (2026-12-11)

Checked against `https://router.huggingface.co/v1/models` (103 served models) and each
repo's `inferenceProviderMapping`. Of the 16 self-host models, only
`LiquidAI/LFM2.5-24B-A2B` is served (provider `liquid`, 128k context, live). That model
is on OpenRouter too but has no live endpoint there. The other 15 have no serverless provider
and no sibling repo on the router; they need a dedicated GPU, either on the cluster or
through a paid Hugging Face Inference Endpoint.

## Vendor APIs and laptop runs (2026-12-11)

- **Mistral API:** all three are retired, per the "Deprecated & retired models" table at
  docs.mistral.ai/getting-started/models/models_overview/:
  `devstral-small-2507` (retired 2026-05-31), `magistral-small-2509` (retired 2026-07-31),
  `labs-devstral-small-2512` (retired 2026-03-31). Self-host only.
- **Alibaba Model Studio:** Qwen3-4B-Instruct-2507, Qwen3-8B and
  Qwen3-30B-A3B-Thinking-2507 are not in the public model or pricing docs (checked
  2026-12-11). Their absence from the docs does not prove they are retired: a call to
  `GET dashscope-intl.aliyuncs.com/compatible-mode/v1/models` with a key would settle it.
- **Laptop:** Apple M4 (base), 32 GB unified memory, Ollama installed. Decode speed
  estimates at Q4 for ~120 GB/s memory bandwidth, to be checked with a smoke test:
  4B ~45 tok/s, 8–9B ~20–25 tok/s, 30B-A3B MoE ~35–45 tok/s, dense 24B ~8 tok/s, dense 32B ~6 tok/s.

## Hugging Face credits plan ($401.41, expiring 2026-12-20)

According to huggingface.co/docs/hub/billing, account credits pay for Inference Providers,
Inference Endpoints, Jobs and GPU Spaces. Inference Providers pass the provider's price
through with no markup.

**A. Inference Providers (router.huggingface.co/v1), 19 models, about $65 at k=4.** Pin a
provider with the `<hf-id>:<provider>` suffix.
gpt-oss-20b, gemma-3-27b-it, Qwen3-30B-A3B-Instruct-2507, Qwen3-Coder-30B-A3B-Instruct,
NVIDIA-Nemotron-3-Nano-30B-A3B, GLM-4.7-Flash, Qwen3.5-9B/27B/35B-A3B, gemma-4-26B-A4B/31B,
Qwen3.6-27B/35B-A3B, Nemotron-3.5-Lightning, granite-4.2-8b, DaisyRose-27B,
Qwen3-Next-80B-A3B, Qwen3-Coder-Next, LFM2.5-24B-A2B.
Not served there: Mistral-Small-3.2, Ministral-3-8B/14B, GLM-4.5-Air, Ripple-65B. Qwen3-32B
is only available with a 40k context.

**B. Inference Endpoints (dedicated vLLM, billed per minute, scale-to-zero after at least
15 min).** AWS A100 80GB costs $2.50/h and H200 $5/h. The candidates are the 8 self-host
models plus Mistral-Small-3.2-24B, Ministral-3-14B and Qwen3-32B (to get 128k context).
At about 2.5–3 h per model at k=4 with 8 parallel trials, this comes to about $90–110.

**C. Optional, with the rest (about $200):**
- A 60 min timeout re-run of the two extra tasks for 4–5 models, to test the time-budget
  question.
- One or two models at 4-bit on a consumer-class GPU (L40S $1.8/h or L4 $0.8/h), as direct
  evidence for the "runs on a consumer GPU" claim.

### Revision 2026-12-11: OpenRouter models are handled separately; HF credits go to self-hosting
With ~$400, the full self-host list fits on HF Inference Endpoints (dedicated vLLM, billed per
minute, deleted after each run):

| GPU (AWS) | models | est. per model, k=4 | subtotal |
|---|---|---|---|
| A100 80GB, $2.50/h | Qwen3-4B-Instruct-2507, Qwen3-8B, Qwen3-30B-A3B-Thinking-2507-FP8, Nemotron-Nano-9B-v2 (needs a parser fix), Devstral-Small-2507, Magistral-Small-2509, Devstral-Small-2-2512, ERNIE-4.5-21B-A3B, Apriel-1.5-15b-Thinker, reka-flash-3 | ~3 h, ~$7.5 | ~$75 |
| H200, $5/h | North-Mini-Code-1.0, Seed-OSS-36B, EXAONE-4.0-32B, Olmo-3-32B-Think, granite-4.0-h-small | ~3.5 h, ~$17.5 | ~$90 |
| serverless (HF router) | LFM2.5-24B-A2B | | ~$2 |

Total is about $170–190 including cold starts. That leaves about $200 for the 60 min timeout
test and for the consumer-GPU (L40S/L4, 4-bit) runs.

### HF Inference Endpoints pilot (2026-12-11), passed
- Qwen3-4B-Instruct-2507 on AWS A100 80GB x1 ($2.50/h), managed vLLM image
  `vllm/vllm-openai:v0.29.0`, cold start ~2.5 min, ~104 tok/s single stream (Modal H100: 152),
  valid agent-format JSON.
- What works: `custom_image={"vLLM": {"url": ..., "port": 8000, "healthRoute": "/health"}}`
  with `container_command=["vllm","serve", <args>]`. Do **not** pass the model path: HF adds
  `--model /repository` itself.
- Auth: a vLLM `--api-key` does not work behind the HF proxy (always 401). Use
  `type="authenticated"` and call the endpoint with an HF token (a fine-grained token with only
  Inference Endpoints permission).
- The endpoint type cannot be changed by update; delete and recreate instead.
- Billing shows usage under Compute Usage → Endpoints. Confirm that the credit balance
  actually decreases (it showed $401.41 with $0.17 of usage).
