# Agent time: LLM inference vs tool execution

Counted trials of included models: 8833; timing computed one way for all of them (8833 from the trajectory; 0 without a trajectory use the agent's own record).

Check against TimedTerminus2's own records (345 trials of Anna's and Kuba's runs): LLM and wall time identical; tool time 11% higher in the reconstruction (agent-side work between steps).

## Share of agent wall time

| | LLM | tool | other |
|---|---|---|---|
| all counted trials | 74% | 24% | 3% |
| solved trials | 85% | 13% | 2% |

Per-model LLM share (all trials): median 73%, range 31%–96%.

Tool time is mostly waiting the agent asked for: the `duration` the agent set on its commands adds up to 79% of all tool time. Per model, tool seconds per command batch range 1.6–33.2 s (median 6.2); the longest belong to older models that ask to wait minutes.

## Time to solution

Solved trials: median 1.3 min (IQR 0.7–2.6), median 6 LLM turns.

Task-adjusted relative time (log time = model + task, solved trials, 42 models with ≥5 solved trials). Spearman correlation with pass rate:

- total time: -0.33
- LLM time: -0.26
- tool time: -0.29

Models with pass rate ≥0.85, fastest first (relative total time, LLM, tool; 1 = panel mean):

| Model | Route | Pass | Rel. total | Rel. LLM | Rel. tool | Mean min/solved | Median turns |
|---|---|---|---|---|---|---|---|
| Inkling 2 Mini | OR | 0.90 | 0.55 | 0.41 | 1.82 | 1.4 | 7 |
| Ergo | eInfra | 0.99 | 0.58 | 0.64 | 0.44 | 1.4 | 6 |
| Qwen3.8-27B (OpenRouter) | OR | 0.93 | 0.68 | 0.67 | 0.92 | 1.6 | 7 |
| Qwen3.8-27B (eInfra) | eInfra | 0.96 | 0.72 | 0.72 | 0.84 | 1.7 | 7 |
| Muse Glimmer 30B | OR | 0.94 | 0.72 | 0.75 | 0.91 | 1.4 | 9 |
| GLM-5.3-Flash | eInfra | 0.95 | 0.74 | 0.84 | 0.42 | 1.9 | 5 |
| Qwen4-35B-A3B | OR | 0.95 | 0.75 | 0.65 | 1.77 | 1.8 | 7 |
| Qwen3.6-27B | HFR | 0.95 | 0.76 | 0.78 | 0.75 | 1.7 | 5 |
| Qwen3.8-Flash-Next | eInfra | 0.96 | 0.76 | 0.68 | 1.71 | 1.9 | 7 |
| DaisyRose-27B | HFR | 0.95 | 0.81 | 0.79 | 1.17 | 1.9 | 7 |
| Flint v1.1 | HF-EP | 0.85 | 1.05 | 1.08 | 1.34 | 2.6 | 8 |
| DeepSeek V4.1 Flash | eInfra | 0.96 | 1.22 | 1.47 | 0.32 | 2.8 | 5 |
| Qwen3.5-27B | HFR | 0.87 | 1.35 | 1.50 | 0.97 | 2.8 | 6 |
| GLM-5.3 | eInfra | 0.95 | 1.55 | 1.86 | 0.36 | 3.5 | 5 |
| Mistral Medium 3.5 | eInfra | 0.90 | 1.96 | 2.20 | 1.52 | 4.5 | 9 |
| Kimi K3.1 Pro | eInfra | 0.98 | 3.82 | 4.68 | 0.30 | 7.3 | 4 |

## Caveats

- LLM time measures model + serving: the same weights are faster or slower on another provider or GPU, and shared endpoints add queueing. Compare LLM time within a route, or treat it as 'as deployed'.
- Tool time is comparable across models (one cluster) but is mostly the agent's own choice: how many commands it runs and how long it asks to wait for each.
- Time-to-solution uses solved trials only, adjusted for the task, so it compares models on the tasks they can do; weak models are compared on easier tasks.
- 'Other' includes a request still running when the agent hit its time limit, so it is large for timeouts and small for solved trials.
