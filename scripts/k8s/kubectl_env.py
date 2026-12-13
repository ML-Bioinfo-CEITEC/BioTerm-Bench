"""Minimal Harbor environment that runs each trial in a Kubernetes pod via kubectl.

Usage (from the repo root):

    PYTHONPATH=scripts/k8s KUBECONFIG=~/.kube/cerit.yaml harbor run \
        --path tasks/gtf-to-bed --agent oracle \
        --environment-import-path kubectl_env:KubectlEnvironment \
        --ek namespace=simecek-ns --ek image_registry=ghcr.io/simecek \
        --ek image_pull_secret=ghcr-pull

Design:
- The pod runs the task's base image (``[environment].docker_image`` in
  task.toml, prefixed with ``image_registry``) as root *inside a user
  namespace* (``hostUsers: false``), so it passes Pod Security "restricted"
  while behaving like the root-only local Docker container.
- The task's ``environment/Dockerfile`` may only contain ``FROM`` and ``RUN``;
  RUN lines are replayed in the pod after start. ``docker-compose.yaml`` may
  only bind-mount relative host paths into ``main``; those are uploaded and
  made read-only when the mount says ``:ro``. Anything else is rejected.
- File transfer is a tar stream through ``kubectl exec -i`` with
  ``--no-same-owner`` (root in a user namespace has no CAP_CHOWN).
"""

from __future__ import annotations

import asyncio
import io
import json
import os
import re
import shlex
import tarfile
import uuid
from pathlib import Path

import yaml

from harbor.environments.base import BaseEnvironment, ExecResult
from harbor.models.environment_type import EnvironmentType
from harbor.models.trial.paths import EnvironmentPaths


class KubectlEnvironment(BaseEnvironment):
    def __init__(
        self,
        *args,
        namespace: str | None = None,
        image_registry: str = "",
        image_pull_secret: str | None = None,
        context: str | None = None,
        pod_ready_timeout_sec: int | str = 900,
        keep_pod: bool | str = False,
        **kwargs,
    ):
        self.namespace = namespace or os.environ.get("K8S_NAMESPACE") or "default"
        self.image_registry = image_registry.rstrip("/")
        self.image_pull_secret = image_pull_secret
        self.context = context
        self.pod_ready_timeout_sec = int(pod_ready_timeout_sec)
        self.keep_pod = str(keep_pod).lower() in ("1", "true", "yes")
        self._run_lines: list[str] = []
        self._mounts: list[tuple[Path, str, bool]] = []  # (host dir, pod path, ro)
        super().__init__(*args, **kwargs)
        slug = re.sub(r"[^a-z0-9-]", "-", self.session_id.lower())[:40].strip("-")
        self.pod_name = f"bt-{slug}-{uuid.uuid4().hex[:6]}"

    # ---- Harbor metadata -------------------------------------------------

    @staticmethod
    def type() -> EnvironmentType:
        return EnvironmentType.GKE  # closest built-in kind; not used for dispatch

    @property
    def is_mounted(self) -> bool:
        return False

    @property
    def supports_gpus(self) -> bool:
        return False

    @property
    def can_disable_internet(self) -> bool:
        return False

    def _validate_definition(self):
        dockerfile = self.environment_dir / "Dockerfile"
        if dockerfile.exists():
            text = re.sub(r"\\\n", " ", dockerfile.read_text())
            for line in text.splitlines():
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                op, _, rest = line.partition(" ")
                if op.upper() == "FROM":
                    continue
                if op.upper() == "RUN":
                    self._run_lines.append(rest.strip())
                    continue
                raise ValueError(f"{dockerfile}: unsupported instruction {op!r}")

        compose = self.environment_dir / "docker-compose.yaml"
        if compose.exists():
            spec = yaml.safe_load(compose.read_text()) or {}
            services = spec.get("services", {})
            if set(spec) - {"services"} or set(services) - {"main"}:
                raise ValueError(f"{compose}: only services.main is supported")
            main = services.get("main") or {}
            if set(main) - {"volumes"}:
                raise ValueError(f"{compose}: only volumes are supported in main")
            for vol in main.get("volumes", []):
                parts = vol.split(":")
                if len(parts) not in (2, 3) or not parts[0].startswith("."):
                    raise ValueError(f"{compose}: unsupported volume {vol!r}")
                ro = len(parts) == 3 and parts[2] == "ro"
                self._mounts.append(
                    ((self.environment_dir / parts[0]).resolve(), parts[1], ro)
                )

        if not self.task_env_config.docker_image:
            raise ValueError("task.toml must set [environment].docker_image")

    # ---- kubectl plumbing ------------------------------------------------

    def _kubectl(self, *args: str) -> list[str]:
        cmd = ["kubectl", "-n", self.namespace]
        if self.context:
            cmd += ["--context", self.context]
        return cmd + list(args)

    async def _run(
        self,
        cmd: list[str],
        stdin: bytes | None = None,
        timeout_sec: float | None = None,
    ) -> tuple[int, bytes, bytes]:
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdin=asyncio.subprocess.PIPE if stdin is not None else None,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            out, err = await asyncio.wait_for(proc.communicate(stdin), timeout_sec)
        except asyncio.TimeoutError:
            proc.kill()
            await proc.wait()
            raise RuntimeError(f"Command timed out after {timeout_sec} seconds")
        return proc.returncode, out, err

    async def _checked(self, cmd: list[str], stdin: bytes | None = None, timeout=300):
        rc, out, err = await self._run(cmd, stdin, timeout)
        if rc != 0:
            raise RuntimeError(f"{' '.join(cmd[:6])} failed ({rc}): {err.decode()}")
        return out

    def _image(self) -> str:
        image = self.task_env_config.docker_image
        return f"{self.image_registry}/{image}" if self.image_registry else image

    def _pod_manifest(self) -> dict:
        cfg = self.task_env_config
        resources = {"cpu": str(cfg.cpus), "memory": f"{cfg.memory_mb}Mi"}
        if cfg.storage_mb:
            resources["ephemeral-storage"] = f"{cfg.storage_mb}Mi"
        spec = {
            "restartPolicy": "Never",
            "hostUsers": False,
            "automountServiceAccountToken": False,
            "securityContext": {"seccompProfile": {"type": "RuntimeDefault"}},
            "containers": [
                {
                    "name": "main",
                    "image": self._image(),
                    "command": ["sleep", "infinity"],
                    "workingDir": cfg.workdir or "/app",
                    "securityContext": {
                        "runAsUser": 0,
                        "runAsNonRoot": False,
                        "allowPrivilegeEscalation": False,
                        "capabilities": {"drop": ["ALL"]},
                    },
                    "resources": {"requests": resources, "limits": resources},
                }
            ],
        }
        if self.image_pull_secret:
            spec["imagePullSecrets"] = [{"name": self.image_pull_secret}]
        return {
            "apiVersion": "v1",
            "kind": "Pod",
            "metadata": {
                "name": self.pod_name,
                "labels": {"app": "bioterm-trial", "task": self.environment_name[:63]},
            },
            "spec": spec,
        }

    # ---- lifecycle -------------------------------------------------------

    async def start(self, force_build: bool) -> None:
        manifest = json.dumps(self._pod_manifest()).encode()
        await self._checked(self._kubectl("create", "-f", "-"), stdin=manifest)
        rc, _, err = await self._run(
            self._kubectl(
                "wait", f"pod/{self.pod_name}", "--for=condition=Ready",
                f"--timeout={self.pod_ready_timeout_sec}s",
            ),
            timeout_sec=self.pod_ready_timeout_sec + 30,
        )
        if rc != 0:
            _, desc, _ = await self._run(self._kubectl("describe", "pod", self.pod_name))
            raise RuntimeError(
                f"pod {self.pod_name} not ready: {err.decode()}\n{desc.decode()[-3000:]}"
            )

        dirs = f"{EnvironmentPaths.agent_dir} {EnvironmentPaths.verifier_dir}"
        await self._must(f"mkdir -p {dirs} && chmod 777 {dirs}")
        for host_dir, pod_path, ro in self._mounts:
            await self.upload_dir(host_dir, pod_path)
            if ro:
                await self._must(f"chmod -R a-w {shlex.quote(pod_path)}")
        for run in self._run_lines:
            await self._must(run, timeout_sec=1800)

    async def _must(self, command: str, timeout_sec: int = 120) -> None:
        res = await self.exec(command, timeout_sec=timeout_sec, user="root")
        if res.return_code != 0:
            raise RuntimeError(f"{command!r} failed: {res.stdout}\n{res.stderr}")

    async def stop(self, delete: bool):
        if self.keep_pod:
            self.logger.info(f"keeping pod {self.pod_name}")
            return
        await self._run(
            self._kubectl("delete", "pod", self.pod_name, "--wait=false"), timeout_sec=60
        )

    # ---- exec and file transfer -----------------------------------------

    async def exec(
        self,
        command: str,
        cwd: str | None = None,
        env: dict[str, str] | None = None,
        timeout_sec: int | None = None,
        user: str | int | None = None,
    ) -> ExecResult:
        user = self._resolve_user(user)
        if user not in (None, 0, "0", "root"):
            raise NotImplementedError(f"non-root user {user!r} is not supported")
        env = self._merge_env(env)
        script = command
        if env:
            exports = " ".join(f"{k}={shlex.quote(v)}" for k, v in env.items())
            script = f"export {exports}; {script}"
        effective_cwd = cwd or self.task_env_config.workdir
        if effective_cwd:
            script = f"cd {shlex.quote(effective_cwd)} && {script}"
        rc, out, err = await self._run(
            self._kubectl("exec", self.pod_name, "-c", "main", "--", "bash", "-c", script),
            timeout_sec=timeout_sec,
        )
        return ExecResult(
            stdout=out.decode(errors="replace"),
            stderr=err.decode(errors="replace"),
            return_code=rc,
        )

    async def _tar_into_pod(self, data: bytes, target_dir: str) -> None:
        q = shlex.quote(target_dir)
        await self._checked(
            self._kubectl(
                "exec", "-i", self.pod_name, "-c", "main", "--", "sh", "-c",
                f"mkdir -p {q} && tar xf - --no-same-owner -C {q}",
            ),
            stdin=data,
            timeout=1800,
        )

    async def upload_file(self, source_path: Path | str, target_path: str):
        source_path = Path(source_path)
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w", format=tarfile.GNU_FORMAT) as tar:
            tar.add(source_path, arcname=Path(target_path).name)
        await self._tar_into_pod(buf.getvalue(), str(Path(target_path).parent))

    async def upload_dir(self, source_dir: Path | str, target_dir: str):
        source_dir = Path(source_dir)
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w", format=tarfile.GNU_FORMAT) as tar:
            for child in sorted(source_dir.iterdir()):
                tar.add(child, arcname=child.name)
        await self._tar_into_pod(buf.getvalue(), target_dir)

    async def _tar_from_pod(self, parent: str, name: str) -> tarfile.TarFile:
        out = await self._checked(
            self._kubectl(
                "exec", self.pod_name, "-c", "main", "--",
                "tar", "cf", "-", "-C", parent, name,
            ),
            timeout=1800,
        )
        return tarfile.open(fileobj=io.BytesIO(out), mode="r")

    async def download_file(self, source_path: str, target_path: Path | str):
        target_path = Path(target_path)
        target_path.parent.mkdir(parents=True, exist_ok=True)
        src = Path(source_path)
        with await self._tar_from_pod(str(src.parent), src.name) as tar:
            member = tar.extractfile(src.name)
            if member is None:
                raise FileNotFoundError(source_path)
            target_path.write_bytes(member.read())

    async def download_dir(self, source_dir: str, target_dir: Path | str):
        target_dir = Path(target_dir)
        target_dir.mkdir(parents=True, exist_ok=True)
        with await self._tar_from_pod(source_dir, ".") as tar:
            tar.extractall(target_dir, filter="data")
