# Cluster pilot handoff (2026-12-11, laptop closed mid-way)

Goal: run one BioTerm task on the CERIT cluster (namespace `simecek-ns`) against one
Hugging Face Inference Endpoint, then scale up the 16 self-host models.

## State when the laptop closed
- `docker push ghcr.io/simecek/bioterm-base:v1` (local amd64 build, 3.2 GB) was started in
  the background; the log is in `tmp/ghcr-push.log`. If it did not finish, rerun it (layers
  already uploaded are skipped).
- After the push: make the package **public** at
  https://github.com/users/simecek/packages/container/bioterm-base/settings
  (Danger zone → Change visibility). Then pods need no pull secret.
- Not done yet: an amd64 `bioterm-rnaseq:v1`, which 4 tasks need
  (`docker buildx build --platform linux/amd64`).
- No HF endpoint is running; nothing is billing.

## Next steps
1. Check the image is pullable anonymously (ghcr token flow → manifest 200).
2. Deploy one HF endpoint (Qwen3-8B, A100) with the recipe in
   `notes/model-panel-candidates-2026-12.md` (pilot section).
3. Run one task from the laptop, with pods on the cluster:
   ```bash
   cd <scratch dir holding harbor_k8s_env.py from origin/windows_configuration:k8s/>
   KUBECONFIG=~/.kube/cerit.yaml PYTHONPATH=. OPENAI_API_KEY=$(cat ~/.cache/huggingface/token) \
   uvx --from 'harbor==0.25.0' --with kubernetes harbor run \
     --path ~/projects/other/BioTerm-Bench/tasks/gtf-to-bed --agent terminus-2 \
     -m openai/Qwen/Qwen3-8B --ak api_base=<endpoint-url>/v1 \
     --env harbor_k8s_env:CeritKubernetesEnvironment \
     --ek namespace=simecek-ns --ek image_registry=ghcr.io/simecek
   ```
4. Delete the endpoint when done.

No access to `cmm-bioit-ns` or `hub.cerit.io/anna_molikova`. The 2 extra tasks are on
branch `origin/dvdkouril/new-tasks`.

## Pilot result (2026-12-11 18:02), pipeline works end to end
- The image `ghcr.io/simecek/bioterm-base:v1` is public; pods in `simecek-ns` pull it with
  no secret. The first pull on a fresh node takes ~1 min.
- Oracle on `gtf-to-bed`: reward 1.0 in 1m15s (Anička's plugin + `uvx harbor==0.25.0`,
  Harbor running on the laptop).
- Qwen3-8B on an HF A100 endpoint (`type="authenticated"`, HF token as `OPENAI_API_KEY`,
  `--reasoning-parser qwen3`, YaRN to 128k), Terminus-2: reward 0, `AgentTimeoutError`.
  This is a **genuine model failure**, not infrastructure: in every turn the model emitted
  JSON with an unescaped `"` inside an awk regex (`[^"]`) and repeated the error after
  feedback. Called directly with the same prompt, the endpoint returns valid JSON in ~37 s;
  the decode speed is ~85 tok/s under the agent.
- Job dirs and the plugin are copied to `tmp/pilot-2026-12-11/`. The endpoint is deleted
  and no pods are left.
- For the full runs, either Harbor stays on the laptop (it must stay awake) or the
  controller pod moves into `simecek-ns`, which needs the HF token as a k8s secret.

## In-cluster controller (2026-12-11 evening), all three tests passed
- Controller Job `harbor-controller` + PVC `bioterm-work` (30Gi nfs-csi) in `simecek-ns`.
  The manifest is `scripts/cluster/controller.yaml`; secrets are `harbor-kubeconfig` and
  `bioterm-keys` (HF_TOKEN, OPENROUTER_API_KEY). Work dir is `/work` with
  `tasks52/` (frozen 50 + David's 2), `jobs/`, `logs/`, `cluster/` (scripts).
- Tests: oracle gtf-to-bed 1.0; OpenRouter gpt-oss-20b on 2 tasks (both 0, genuine
  failures); HF endpoint Qwen3-4B on 2 tasks via `run_hf_model.py` (create → run → delete,
  5 min, both 0, no errors).
- Overnight: `nohup bash /work/cluster/overnight.sh > /work/overnight.log 2>&1 &`
  (HF lane: 6 models, -n 5; OR lane: `or_models.txt`, -n 3; k=1).
- The `ghcr.io/simecek/bioterm-rnaseq:v1` package needs to be made public (4 rnaseq tasks).
- Copy results back: `kubectl cp simecek-ns/<controller-pod>:/work/jobs ./jobs-cluster`.

## Overnight run, 2026-12-11 → 12 (chained after the smoke run)
- Smoke run: 31 models × 3 easy tasks (insert-size-stats, fastq-expected-errors-nohint,
  tpm-normalize), k=1, $1 cap; log `/work/smoke.log`, jobs `*-k1-smoke`.
- `/work/chain_overnight.sh` waits for the smoke run, then starts
  `overnight.sh` with defaults: 52 tasks, k=1, $5/model, pods HF=4 HFR=3 OR=2; log
  `/work/overnight.log`, jobs `*-k1-20261211`.
- Models: 6 HF endpoints, 16 HF router (`hfr_models.txt`), 9 OpenRouter (`or_models.txt`),
  all ≤40B. Qwen3-Coder-30B was removed (it consumed $50 in Anička's run).

### Morning checklist
```bash
export KUBECONFIG=~/.kube/cerit.yaml
kubectl exec -n simecek-ns job/harbor-controller -- tail -40 /work/overnight.log
kubectl exec -n simecek-ns job/harbor-controller -- python3 /work/cluster/summarize.py 20261211
bash scripts/cluster/sync_results.sh 20261211      # copy finished jobs → results_per_model/
```
- Check that no `bt-*` endpoint is left at https://ui.endpoints.huggingface.co, and look at
  the HF billing page and the OpenRouter key usage.
- Jobs with `BUDGET_EXCEEDED` hit the $5 cap; look at their trajectories before rerunning.
- `timing` in results_per_model is reconstructed (`add_timing.py`, "reconstructed": true);
  validated against December: llm/wall exact, tool time ±20%.

### Morning, in addition (see notes/overnight-status-2026-12-11.md)
- `kubectl exec ... -- tail -30 /work/cleanup.log`: the infra-error re-run pass runs after the overnight run.
  Sync results only after it prints `CLEANUP DONE`.
- Quota lesson: 9 task pods + controller saturate `simecek-ns` (20 CPU / 40 GiB). The plugin now waits for
  quota; for k=4 runs consider ≤8 pods or a smaller controller request.
