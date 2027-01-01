"""File and directory transfers through the Harbor Kubernetes environment."""

import asyncio
import json
import shlex
import shutil
import tarfile
import tempfile
from pathlib import Path

from .transport import KubernetesTransportError


class PodTransfers:
    async def upload_dir(self, source_dir, target_dir):
        await self._call(["exec", self.pod, "--", *self._guard(["mkdir", "-p", "--", target_dir])],
                         timeout=180, replay_transfer=True)
        account = getattr(self, "_agent_identity", None) if target_dir == "/solution" else None
        ownership = ["--same-owner", "--numeric-owner"] if account else ["--no-same-owner"]
        with tempfile.TemporaryFile() as archive:
            with tarfile.open(fileobj=archive, mode="w") as tar:
                for path in Path(source_dir).iterdir():
                    tar.add(path, arcname=path.name, filter=account.solution_member if account else None)
            size = archive.tell()
            archive.seek(0)
            await self._call(["exec", "-i", self.pod, "--",
                              *self._guard(["tar", *ownership, "-xf", "-", "-C", target_dir])],
                             stdin=archive, timeout=270, replay_transfer=True,
                             transfer=f"directory upload ({size} bytes)")

    async def upload_file(self, source_path, target_path):
        parent = shlex.quote(str(Path(target_path).parent))
        command = f"mkdir -p -- {parent} && cat > {shlex.quote(target_path)}"
        with Path(source_path).open("rb") as stream:
            await self._call(["exec", "-i", self.pod, "--", *self._guard(["/bin/sh", "-c", command])],
                             stdin=stream, timeout=270, replay_transfer=True,
                             transfer=f"file upload ({Path(source_path).stat().st_size} bytes)")

    async def download_file(self, source_path, target_path):
        if not self.created:
            return
        target = Path(target_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as stream:
            temporary = Path(stream.name)
        try:
            with temporary.open("wb") as stream:
                await self._call(["exec", self.pod, "--", *self._guard(["cat", "--", source_path])],
                                 stdout=stream, timeout=180, replay_transfer=True)
            temporary.replace(target)
        finally:
            temporary.unlink(missing_ok=True)

    async def download_dir(self, source_dir, target_dir):
        if not self.created:
            return
        target = Path(target_dir)
        target.mkdir(parents=True, exist_ok=True)
        deadline = asyncio.get_running_loop().time() + 180
        for attempt in range(3):
            try:
                with tempfile.TemporaryFile() as archive, tempfile.TemporaryDirectory(dir=target.parent) as staging:
                    remaining = deadline - asyncio.get_running_loop().time()
                    if remaining <= 0:
                        raise KubernetesTransportError("Kubernetes exec transfer timed out")
                    # Compress retries so a stream limit cannot repeatedly cut the same large tar.
                    flags = "-cf" if not attempt else "-czf"
                    await self._call(["exec", self.pod, "--",
                                      *self._guard(["tar", flags, "-", "-C", source_dir, "."])],
                                     stdout=archive, timeout=remaining, replay_transfer=True)
                    size = archive.tell()
                    archive.seek(0)
                    self._extract_archive(archive, staging, compressed=bool(attempt))
                    raw_log = Path(staging) / "claude-code.txt"
                    install_claude_log = (source_dir == "/logs/agent"
                                          and target == self.trial_paths.agent_dir
                                          and raw_log.is_file())
                    if install_claude_log:
                        raw_log.replace(target / raw_log.name)
                    shutil.copytree(staging, target, dirs_exist_ok=True)
                    if install_claude_log:
                        from cosmosforge.core.k8s.scheduling.agent_exec import share_claude_log

                        share_claude_log(target)
                    return
            except (tarfile.ReadError, EOFError) as exc:
                if attempt == 2:
                    raise KubernetesTransportError(
                        f"Incomplete Kubernetes directory archive after 3 transfers ({size} bytes on last transfer)") from exc
            except (RuntimeError, OSError, TimeoutError) as exc:
                if getattr(self, "role", None) == "verifier":
                    detail = await self._record_verifier_download_failure(exc)
                    if detail.get("reason") == "OOMKilled":
                        raise RuntimeError("Verifier container was OOMKilled (exit code 137)") from exc
                raise

    @staticmethod
    def _extract_archive(archive, staging, *, compressed):
        def files_only(member, path):
            if not (member.isfile() or member.isdir()):
                raise tarfile.FilterError(f"Unsupported artifact entry: {member.name}")
            return tarfile.data_filter(member, path)

        with tarfile.open(fileobj=archive, mode="r:gz" if compressed else "r:") as tar:
            tar.extractall(staging, filter=files_only)
            # tarfile accepts EOF at a member boundary, including after a complete
            # early file. Require both end records at the next header offset.
            tar.fileobj.seek(tar.offset)
            if tar.fileobj.read(1024) != bytes(1024):
                raise tarfile.ReadError("Missing tar end records")

    async def _record_verifier_download_failure(self, exc):
        detail = {"error": str(exc)[:1000] or type(exc).__name__,
                  "storage_mb": getattr(self, "pod_storage_mb", None),
                  "implicit_storage": getattr(self, "implicit_pod_storage", False)}
        try:
            _, out, _ = await self._call(["get", "pod", self.pod, "-o", "json"], timeout=8, check=False)
            status = json.loads(out).get("status", {})
            for key in ("phase", "reason", "message"):
                if status.get(key):
                    detail[key] = status[key][:1000]
            for container in status.get("containerStatuses", []):
                if container.get("name") == "task":
                    ended = container.get("state", {}).get("terminated", {})
                    if ended.get("reason"):
                        detail.setdefault("reason", ended["reason"])
                    if "exitCode" in ended:
                        detail["exitCode"] = ended["exitCode"]
        except (RuntimeError, OSError, TimeoutError, ValueError):
            pass
        try:
            (self.trial_paths.trial_dir / "k8s-verifier-download-error.json").write_text(json.dumps(detail))
        except OSError:
            pass
        return detail
