# Running BioTerm-Bench on CERIT-SC Kubernetes

Harbor runs in a long-lived **controller pod**. Every trial gets its own
**sandbox pod**, created by [`harbor_k8s_env.py`](harbor_k8s_env.py)
(`CeritKubernetesEnvironment`). Sandbox pods carry the label
`app=bioterm-harbor-sandbox` and are deleted when their trial ends.

```
controller pod (harbor, uid 1000) ──k8s API──▶ sandbox pod per trial
  PVC: repo, jobs/, $HOME                        image: bioterm-*:v1 from a registry
  kubeconfig of your Rancher account
```

**Status (2026-11-30):** the oracle passes all 50 frozen v1.0 tasks on
`cmm-bioit-ns` (`-n 4`, about 16 minutes).

## Cluster constraints this design follows

These were checked against `cmm-bioit-ns` (Kubernetes v1.36, November 2026).

| Constraint | Consequence |
| --- | --- |
| Pod Security `restricted` is enforced: no `runAsUser: 0`, all capabilities dropped | The sandbox runs as root **inside a user namespace** (`hostUsers: false`). It looks like the root-only local Docker container, but `chown`, `su` and `setgid` fail. |
| `su` is unavailable | Harbor's per-command `user=` is ignored, so everything runs as the container's root. BioTerm images define no `USER`, so local runs behave the same way. |
| The LimitRange sets a default limit of 512Mi / 1 CPU | Limits are always set explicitly (defaults to limits = task requests). |
| Regular users cannot create a ServiceAccount + Role | The controller uses your own Rancher account through a kubeconfig mounted from a secret. |
| Pods have no direct internet egress | The controller reaches pypi/GitHub through `proxy.muni.cz:3128`; Rancher and e-INFRA (`.e-infra.cz`) go direct. Sandbox pods get no proxy: none of the 50 v1.0 tasks needs the network. |
| BLAST+ sends a usage report to NCBI on every run and waits for the connection to time out without egress | Sandbox pods get `BLAST_USAGE_REPORT=false` (`SANDBOX_ENV` in the plugin). Without it, `ortholog-rbh-clusters` exceeds its 900 s timeout. |
| Exec stdin does not reliably get through the Rancher API proxy | Uploads go as base64 chunks in exec arguments. Downloads, which use stdout, work normally. |

Each task's `environment/Dockerfile` (`FROM <docker_image>` + `RUN`) is
replayed after the pod starts. The bind mounts in `docker-compose.yaml`
(`../data:/app/data:ro`) are uploaded and made read-only. Any other
Dockerfile or compose content is rejected rather than approximated.

## One-time setup

1. **Images.** Build `bioterm-base:v1` and `bioterm-rnaseq:v1`
   (`scripts/build_images.sh --load`) and push them to a registry the cluster
   can pull from, for example a project in `hub.cerit.io`. Pass the prefix as
   `--ek image_registry=<registry>/<project>`. A rebuilt image has a different
   digest from `configs/benchmark_v1.0_manifest.json`; record the digests you
   ran with.
2. **Pull secret** (private registry projects only). Pass its name as
   `--ek image_pull_secret=<name>`:

   ```bash
   kubectl create secret docker-registry cerit-pull -n cmm-bioit-ns \
     --docker-server=hub.cerit.io --docker-username='<user>' --docker-password='<token>'
   ```

   Anyone with access to the namespace can read this secret. Prefer a
   pull-only robot account; if you must use a personal CLI secret, regenerate
   it after the runs.
3. **Secrets for the controller.**

   ```bash
   kubectl create secret generic einfra-token -n cmm-bioit-ns --from-literal=token='...'
   kubectl create secret generic harbor-kubeconfig -n cmm-bioit-ns \
     --from-file=config=$HOME/.kube/config
   ```

   The Rancher token expires; see the header of
   [`harbor-controller.yaml`](harbor-controller.yaml) for how to refresh it.
4. **Controller.** Use `create`, not `apply` (see the manifest header):

   ```bash
   kubectl create -f k8s/harbor-controller.yaml
   kubectl exec -it -n cmm-bioit-ns job/harbor-controller -- bash
   ```

5. **Inside the controller**, once. `$HOME` is on the PVC, so this persists:

   ```bash
   cd /mnt/data/ceitec_cfg/bioterm
   git config --global --add safe.directory '*'   # NFS shows files under a different uid
   git clone <repo-url> BioTerm-Bench              # or git pull
   curl -LsSf https://astral.sh/uv/install.sh | sh
   uv tool install 'harbor==0.25.0' --with kubernetes
   KV=$(curl -Ls https://dl.k8s.io/release/stable.txt)
   curl -Lso ~/bin/kubectl "https://dl.k8s.io/release/$KV/bin/linux/amd64/kubectl" && chmod +x ~/bin/kubectl
   ```

`harbor_k8s_env.py` subclasses Harbor's GKE environment internals and is
tested against **harbor 0.25.0 only**. Re-test it before upgrading Harbor.

## Running

Start long runs with `nohup` inside the controller, so a dropped
`kubectl exec` session does not kill them.

```bash
cd /mnt/data/ceitec_cfg/bioterm/BioTerm-Bench
ENV_ARGS="--env harbor_k8s_env:CeritKubernetesEnvironment \
  --ek image_registry=hub.cerit.io/<project> --ek image_pull_secret=cerit-pull"

# Oracle check of the frozen 50 (expect 1.0 everywhere). tasks/ also holds
# development tasks, so copy the frozen set out first.
mkdir -p ../tasks_v1
awk -F'\t' 'NR>1{print $2}' configs/benchmark_v1.0_tasks.tsv \
  | while read t; do cp -r "tasks/$t" ../tasks_v1/; done
nohup harbor run --path ../tasks_v1 --agent oracle $ENV_ARGS -n 4 \
  --job-name k8s-oracle > ../oracle.log 2>&1 &

# Single model
harbor run --path tasks/<task> --agent terminus-2 \
    -m openai/<model> --ak api_base=https://llm.ai.e-infra.cz/v1 $ENV_ARGS
```

The namespace comes from `POD_NAMESPACE` (set by the manifest). Outside the
cluster, pass `--ek namespace=cmm-bioit-ns`; the current kubeconfig context is
used, or `HARBOR_K8S_CONTEXT` if set.

Other `--ek` options: `cpu_limit_multiplier`, `memory_limit_multiplier` (both
default to 1.0), `pod_ready_timeout_sec` (default 900, which covers the first
pull of a large image), and `keep_pods=true` (debugging only; a kept pod holds
quota until you delete it).

## Cleanup

```bash
kubectl get pods -n cmm-bioit-ns -l app=bioterm-harbor-sandbox
kubectl delete pods -n cmm-bioit-ns -l app=bioterm-harbor-sandbox   # only when no job is running
```
