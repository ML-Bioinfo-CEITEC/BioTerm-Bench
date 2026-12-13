# e-INFRA provider notes — 2026-08-12

The endpoint is OpenAI-compatible at `https://llm.ai.e-infra.cz/v1/`. Access was
validated with `GET /models`; credentials are passed only through the
`EINFRA_AI_TOKEN` process environment.

CERIT-SC documents that the service is shared, benchmark traffic requires prior
coordination, queueing confounds wall-clock measurements, and exact model names
may be retired. Coordination for this study is confirmed. Consequently:

- only one model job runs at a time;
- trial concurrency starts at one and is capped at two;
- wall time is operational metadata, not an intrinsic speed measurement;
- exact model identifiers and status metadata are snapshotted at run time;
- aliases are never substituted silently.

Panel order: `gemma4`, `gpt-oss-120b`, `mistral-medium-3.5`,
`qwen3.5-122b`, `deepseek-v4-flash`, `deepseek-v4-flash-thinking`,
`qwen3.5-int4`, `glm-5.2`, and `kimi-k3`.

Source: https://docs.cerit.io/en/docs/ai-as-a-service/chat-ai
