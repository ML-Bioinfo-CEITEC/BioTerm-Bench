"""Harbor environment that runs BioTerm-Bench trials as pods on CERIT-SC Kubernetes.

Usage (from a pod in the cluster, or from a machine with a kubeconfig):

    PYTHONPATH=k8s harbor run --path tasks/<task> --agent oracle \
        --env harbor_k8s_env:CeritKubernetesEnvironment \
        --ek namespace=cmm-bioit-ns --ek image_registry=<registry/prefix>

Why this is not Harbor's built-in ``gke`` environment
-----------------------------------------------------
The GKE environment is reused for exec, tar-based file transfer and pod
lifecycle, but three of its assumptions do not hold on CERIT-SC:

* The namespace enforces Pod Security ``restricted``. GKE pods run as plain
  root (``runAsUser: 0``), which is rejected. Task pods here run as root
  *inside a user namespace* (``hostUsers: false``): uid 0 in the container is
  an unprivileged uid on the node, all capabilities are dropped, and the pod
  passes ``restricted``. File ownership and permissions inside the sandbox
  behave like the root-only Docker containers used for local runs, except that
  ``chown``/``su``/``setgid`` fail (no capabilities).
* Because ``su`` cannot work, every command runs as the container user (root);
  Harbor's per-command ``user`` argument is ignored. BioTerm images define no
  ``USER``, so this matches local Docker behaviour.
* Images are not built. Every BioTerm task sets ``[environment] docker_image``
  and ships a trivial ``environment/Dockerfile`` (``FROM <docker_image>`` plus
  ``RUN`` lines) and a ``docker-compose.yaml`` that only bind-mounts task data.
  The pod runs the prebuilt image (optionally re-prefixed with a registry),
  the ``RUN`` lines are executed after start, and bind-mount sources are
  uploaded to their targets. Anything beyond that is rejected loudly rather
  than silently approximated.

The namespace's LimitRange injects a 512Mi default memory limit, so limits are
always set explicitly (default: limits == requests, Guaranteed-like QoS).

Pinned to harbor==0.25.0: this subclasses GKEEnvironment internals.
"""

from __future__ import annotations

import base64
import gzip
import io
import os
import shlex
import tarfile
import uuid
from pathlib import Path, PurePosixPath
from typing import Any, override

import yaml

from harbor.environments.capabilities import EnvironmentCapabilities
from harbor.environments.tar_transfer import pack_dir_to_bytes
from harbor.environments.gke import (
    GKEEnvironment,
    KubernetesClientManager,
    _sanitize_kubernetes_resource_name,
)
from harbor.models.task.config import EnvironmentConfig
from harbor.models.trial.paths import TrialPaths

try:
    from kubernetes import client as k8s_client
    from kubernetes import config as k8s_config
except ImportError as exc:  # pragma: no cover - surfaced by preflight
    raise ImportError(
        "harbor_k8s_env needs the 'kubernetes' package in Harbor's environment: "
        "uv tool install 'harbor==0.25.0' --with kubernetes"
    ) from exc

SANDBOX_LABEL = "bioterm-harbor-sandbox"

# Sandbox pods have no internet egress. BLAST+ phones home with a usage report
# on every run and waits for the connection to time out, which made
# ortholog-rbh-clusters (6 BLAST calls) exceed its timeout. Locally the report
# succeeds quickly, so disabling it keeps k8s runs equivalent to Docker runs.
SANDBOX_ENV = {"BLAST_USAGE_REPORT": "false"}
# One exec argument may not exceed MAX_ARG_STRLEN (128 KiB) on Linux.
_UPLOAD_CHUNK_CHARS = 96_000
_SA_NAMESPACE_FILE = Path("/var/run/secrets/kubernetes.io/serviceaccount/namespace")


class _ClusterClientManager(KubernetesClientManager):
    """Loads in-cluster credentials when available, else the local kubeconfig."""

    _instance = None

    def _init_client(self, cluster_name: str, region: str, project_id: str):
        if self._initialized:
            return
        try:
            k8s_config.load_incluster_config()
        except k8s_config.ConfigException:
            k8s_config.load_kube_config(context=os.environ.get("HARBOR_K8S_CONTEXT"))
        self._initialized = True
        self._cluster_name = cluster_name
        self._region = region
        self._project_id = project_id


def _default_namespace() -> str | None:
    if ns := os.environ.get("POD_NAMESPACE"):
        return ns
    if _SA_NAMESPACE_FILE.exists():
        return _SA_NAMESPACE_FILE.read_text().strip()
    try:
        _, context = k8s_config.list_kube_config_contexts(
            context=os.environ.get("HARBOR_K8S_CONTEXT")
        )
        return context["context"].get("namespace")
    except Exception:
        return None


def _as_bool(value: Any) -> bool:
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "on"}
    return bool(value)


class CeritKubernetesEnvironment(GKEEnvironment):
    """Single-container Harbor sandbox on a Pod-Security-``restricted`` cluster."""

    @classmethod
    @override
    def preflight(cls) -> None:
        if _SA_NAMESPACE_FILE.exists():
            return
        kubeconfig = Path(os.environ.get("KUBECONFIG", Path.home() / ".kube" / "config"))
        if not kubeconfig.exists():
            raise SystemExit(
                "No in-cluster service account and no kubeconfig found "
                f"({kubeconfig}). Run inside the cluster or set KUBECONFIG."
            )

    def __init__(
        self,
        environment_dir: Path,
        environment_name: str,
        session_id: str,
        trial_paths: TrialPaths,
        task_env_config: EnvironmentConfig,
        namespace: str | None = None,
        image_registry: str = "",
        image_pull_secret: str | None = None,
        cpu_limit_multiplier: float | str = 1.0,
        memory_limit_multiplier: float | str = 1.0,
        pod_ready_timeout_sec: int | str = 900,
        keep_pods: bool | str = False,
        **kwargs,
    ):
        namespace = namespace or _default_namespace()
        if not namespace:
            raise ValueError(
                "Kubernetes namespace unknown: pass --ek namespace=<ns> or set POD_NAMESPACE."
            )
        super().__init__(
            environment_dir=environment_dir,
            environment_name=environment_name,
            session_id=session_id,
            trial_paths=trial_paths,
            task_env_config=task_env_config,
            cluster_name="cerit",
            region="-",
            namespace=namespace,
            registry_location="-",
            registry_name="-",
            project_id="-",
            memory_limit_multiplier=float(memory_limit_multiplier),
            **kwargs,
        )
        # Compose files are translated (see _apply_compose_volumes), never run.
        self._compose_mode = False
        self._dind = None

        self.image_registry = image_registry.strip().rstrip("/")
        self.image_pull_secret = image_pull_secret or None
        self.pod_ready_timeout_sec = int(pod_ready_timeout_sec)
        self.keep_pods = _as_bool(keep_pods)

        # Explicit limits are mandatory here: the namespace LimitRange would
        # otherwise inject a 512Mi/1 CPU default below the task's request.
        cpu_mult = float(cpu_limit_multiplier)
        if self.cpu_limit is None and self.cpu_request is not None:
            self.cpu_limit = f"{float(self.cpu_request) * cpu_mult:g}"
        if self.memory_limit is None and self.memory_request is not None:
            req_mb = int(self.memory_request.removesuffix("Mi"))
            self.memory_limit = f"{int(req_mb * float(memory_limit_multiplier))}Mi"

        self._run_steps = self._parse_dockerfile()
        self._compose_mounts = self._parse_compose()
        self._warned_user = False

    # ------------------------------------------------------------------ config

    @property
    @override
    def capabilities(self) -> EnvironmentCapabilities:
        return EnvironmentCapabilities(
            gpus=False, tpus=False, disable_internet=False, docker_compose=False
        )

    @property
    @override
    def _uses_compose(self) -> bool:
        return False

    @override
    def _validate_definition(self):
        if not self.task_env_config.docker_image:
            raise ValueError(
                f"{self.environment_name}: CeritKubernetesEnvironment needs a prebuilt "
                "[environment] docker_image; it does not build images."
            )

    def _parse_dockerfile(self) -> list[str]:
        """Return RUN commands from a ``FROM <docker_image>`` + ``RUN`` Dockerfile."""
        path = self.environment_dir / "Dockerfile"
        if not path.exists():
            return []
        logical: list[str] = []
        buf = ""
        for raw in path.read_text().splitlines():
            line = raw.strip()
            if not buf and (not line or line.startswith("#")):
                continue
            if line.endswith("\\"):
                buf += line[:-1] + " "
                continue
            logical.append((buf + line).strip())
            buf = ""
        if buf.strip():
            logical.append(buf.strip())

        steps: list[str] = []
        for i, instr in enumerate(logical):
            keyword, _, rest = instr.partition(" ")
            keyword = keyword.upper()
            if i == 0:
                base = rest.split()[0] if rest.split() else ""
                if keyword != "FROM" or base != self.task_env_config.docker_image:
                    raise ValueError(
                        f"{path}: first instruction must be 'FROM "
                        f"{self.task_env_config.docker_image}', got {instr!r}"
                    )
            elif keyword == "RUN" and not rest.lstrip().startswith("["):
                steps.append(rest.strip())
            else:
                raise ValueError(
                    f"{path}: unsupported instruction {instr!r}; only FROM and "
                    "shell-form RUN can be replayed on a prebuilt image."
                )
        return steps

    def _parse_compose(self) -> list[tuple[Path, str, bool]]:
        """Return (host_source, container_target, read_only) bind mounts of 'main'."""
        path = self.environment_dir / "docker-compose.yaml"
        if not path.exists():
            return []
        spec = yaml.safe_load(path.read_text()) or {}
        services = spec.get("services") or {}
        if set(services) - {"main"} or set(spec) - {"services"}:
            raise ValueError(f"{path}: only a single 'main' service is supported.")
        main = services.get("main") or {}
        if set(main) - {"volumes"}:
            raise ValueError(
                f"{path}: unsupported keys {sorted(set(main) - {'volumes'})}; "
                "only bind-mount volumes are translated."
            )
        mounts: list[tuple[Path, str, bool]] = []
        for vol in main.get("volumes") or []:
            if isinstance(vol, str):
                parts = vol.split(":")
                src, dst = parts[0], parts[1]
                ro = len(parts) > 2 and "ro" in parts[2].split(",")
            else:
                if vol.get("type", "bind") != "bind":
                    raise ValueError(f"{path}: only bind mounts are supported: {vol}")
                src, dst, ro = vol["source"], vol["target"], bool(vol.get("read_only"))
            source = (self.environment_dir / src).resolve()
            if not source.exists():
                raise FileNotFoundError(f"{path}: bind-mount source {source} missing")
            mounts.append((source, dst, ro))
        return mounts

    @override
    def _get_image_url(self) -> str:
        image = self.task_env_config.docker_image
        assert image
        first = image.split("/")[0]
        has_registry = "/" in image and ("." in first or ":" in first or first == "localhost")
        if self.image_registry and not has_registry:
            return f"{self.image_registry}/{image}"
        return image

    async def _image_exists(self) -> bool:
        return True

    async def _build_and_push_image(self):
        raise RuntimeError("CeritKubernetesEnvironment never builds images.")

    async def _ensure_client(self):
        if self._client_manager is None:
            self._client_manager = await _ClusterClientManager.get_instance()
        if self._core_api is None:
            self._core_api = await self._client_manager.get_client(
                self.cluster_name, self.region, self.project_id
            )

    @override
    def _resolve_user(self, user: str | int | None) -> str | int | None:
        # `su` needs CAP_SETGID, which a restricted pod does not have.
        requested = user if user is not None else self.default_user
        if requested not in (None, 0, "root") and not self._warned_user:
            self.logger.warning(
                f"Ignoring requested user {requested!r}: commands run as the "
                "container's root (user-namespaced) on this cluster."
            )
            self._warned_user = True
        return None

    # --------------------------------------------------------------- lifecycle

    def _pod_spec(self) -> k8s_client.V1Pod:
        requests = {"cpu": self.cpu_request, "memory": self.memory_request,
                    "ephemeral-storage": self.ephemeral_storage_request}
        limits = {"cpu": self.cpu_limit, "memory": self.memory_limit}
        return k8s_client.V1Pod(
            api_version="v1",
            kind="Pod",
            metadata=k8s_client.V1ObjectMeta(
                name=self.pod_name,
                namespace=self.namespace,
                labels={
                    "app": SANDBOX_LABEL,
                    "session": self.pod_name,
                    "environment": _sanitize_kubernetes_resource_name(
                        self.environment_name
                    ),
                },
            ),
            spec=k8s_client.V1PodSpec(
                automount_service_account_token=False,
                enable_service_links=False,
                host_users=False,
                restart_policy="Never",
                termination_grace_period_seconds=5,
                image_pull_secrets=(
                    [k8s_client.V1LocalObjectReference(name=self.image_pull_secret)]
                    if self.image_pull_secret
                    else None
                ),
                security_context=k8s_client.V1PodSecurityContext(
                    seccomp_profile=k8s_client.V1SeccompProfile(type="RuntimeDefault"),
                ),
                containers=[
                    k8s_client.V1Container(
                        name="main",
                        image=self._get_image_url(),
                        image_pull_policy="IfNotPresent",
                        args=["sleep", "infinity"],
                        env=[
                            k8s_client.V1EnvVar(name=k, value=v)
                            for k, v in {**SANDBOX_ENV, **self._startup_env()}.items()
                        ],
                        security_context=k8s_client.V1SecurityContext(
                            run_as_user=0,
                            run_as_group=0,
                            allow_privilege_escalation=False,
                            capabilities=k8s_client.V1Capabilities(drop=["ALL"]),
                        ),
                        resources=k8s_client.V1ResourceRequirements(
                            requests={k: v for k, v in requests.items() if v} or None,
                            limits={k: v for k, v in limits.items() if v} or None,
                        ),
                    )
                ],
            ),
        )

    async def _create_pod_waiting_for_quota(self, spec, max_wait_sec: float = 1800.0):
        """Create the pod; if the namespace ResourceQuota is full, wait and retry.

        Added 2026-12-12 (simecek-ns): with the namespace at its quota, a new trial's pod
        was created before the previous trial's pod had terminated, the API answered
        403 "exceeded quota", and the trial failed instantly with RuntimeError. Waiting
        for quota instead turns that into a short delay.
        """
        import asyncio
        import time

        start = time.monotonic()
        delay = 20.0
        while True:
            try:
                return await self._create_pod(spec)
            except Exception as e:  # noqa: BLE001 - kubernetes ApiException or wrapped RuntimeError
                if "exceeded quota" not in str(e) or time.monotonic() - start > max_wait_sec:
                    raise
                self.logger.warning(f"{self.pod_name}: namespace quota full, retrying in {delay:.0f}s")
                await asyncio.sleep(delay)
                delay = min(delay * 1.5, 60.0)

    @override
    async def start(self, force_build: bool):
        if force_build:
            self.logger.warning("force_build ignored: images are prebuilt.")
        await self._ensure_client()
        await self._create_pod_waiting_for_quota(self._pod_spec())
        await self._wait_for_pod_ready(timeout_sec=self.pod_ready_timeout_sec)
        await self._wait_for_container_exec_ready()

        mkdir = await self.ensure_dirs(self._mount_targets(writable_only=True))
        if mkdir is not None and mkdir.return_code != 0:
            raise RuntimeError(f"Failed to create Harbor dirs in {self.pod_name}: {mkdir.stderr}")

        for step in self._run_steps:
            result = await self.exec(step, timeout_sec=600)
            if result.return_code != 0:
                raise RuntimeError(
                    f"Dockerfile RUN step failed in {self.pod_name}: {step!r}\n"
                    f"{result.stdout}\n{result.stderr}"
                )

        for source, target, read_only in self._compose_mounts:
            if source.is_dir():
                await self.upload_dir(source, target)
            else:
                await self.upload_file(source, target)
            if read_only:
                await self.exec(f"chmod -R a-w {shlex.quote(target)}")

        await self._upload_environment_dir_after_start()

    # ----------------------------------------------------------- file uploads
    #
    # GKEEnvironment streams a tar archive over the exec websocket's stdin.
    # Through the Rancher API proxy that stdin never reaches the process (the
    # upload silently produces an empty directory), so uploads are sent as
    # base64 chunks in exec arguments instead; stdout-based downloads work.

    async def _extract_tar(self, tar_bytes: bytes, target_dir: str) -> None:
        payload = base64.b64encode(gzip.compress(tar_bytes)).decode("ascii")
        staging = f"/tmp/.harbor-upload-{uuid.uuid4().hex}.b64"
        for i in range(0, len(payload), _UPLOAD_CHUNK_CHARS) or [0]:
            chunk = payload[i : i + _UPLOAD_CHUNK_CHARS]
            result = await self.exec(f"printf %s {chunk} >> {staging}", timeout_sec=60)
            if result.return_code != 0:
                raise RuntimeError(f"Upload staging to {self.pod_name} failed: {result.stderr}")
        q_target = shlex.quote(target_dir)
        result = await self.exec(
            f"mkdir -p {q_target} && base64 -d {staging} | "
            f"tar xzf - --no-same-owner -C {q_target}; rc=$?; rm -f {staging}; exit $rc",
            timeout_sec=300,
        )
        if result.return_code != 0:
            raise RuntimeError(
                f"Extracting upload into {target_dir} in {self.pod_name} failed "
                f"(rc={result.return_code}): {result.stderr}"
            )

    @override
    async def upload_dir(self, source_dir: Path | str, target_dir: str):
        await self._ensure_client()
        source_dir = Path(source_dir)
        if not source_dir.is_dir():
            self.logger.warning(f"No files to upload from {source_dir}")
            return
        await self._extract_tar(pack_dir_to_bytes(source_dir).getvalue(), target_dir)
        self.logger.debug(f"Uploaded {source_dir} to {target_dir}")

    @override
    async def upload_file(self, source_path: Path | str, target_path: str):
        await self._ensure_client()
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w") as tar:
            tar.add(str(source_path), arcname=PurePosixPath(target_path).name)
        await self._extract_tar(buf.getvalue(), str(PurePosixPath(target_path).parent))

    @override
    async def stop(self, delete: bool):
        # A kept pod runs `sleep infinity` and holds quota indefinitely, so pods
        # are deleted regardless of Harbor's --no-delete (which exists to keep
        # local Docker images) unless keep_pods is set explicitly.
        await self._delete_pod_and_release(delete=not self.keep_pods)
