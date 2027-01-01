"""Cache public Linux images through an operator-managed Singapore relay."""

import base64
import fcntl
import hashlib
import json
import os
import re
import shlex
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic, sleep, time

from cosmosforge import config

_PUBLIC = {"docker.io", "ghcr.io", "quay.io", "public.ecr.aws", "registry.k8s.io", "mcr.microsoft.com"}
_REF = re.compile(r"[a-z0-9][a-z0-9./_-]*(?::[A-Za-z0-9_][A-Za-z0-9_.-]{0,127})?(?:@sha256:[a-f0-9]{64})?")
MAX_RELAY_SECONDS = 480


def build_relay_budget(build_timeout):
    return min(MAX_RELAY_SECONDS, build_timeout / 3)


def public_image(image):
    if not _REF.fullmatch(image) or image.lower() == "scratch" or ".." in image or "//" in image:
        return None
    if "/" in image:
        host = image.split("/", 1)[0]
        if "." in host or host == "localhost":
            if host not in _PUBLIC:
                return None
            if host != "docker.io":
                return image
            image = image.removeprefix("docker.io/")
    return "docker.io/" + (image if "/" in image else "library/" + image)


def fetch(image, output, timeout, *, preparation_budget=False):
    """Return a local image tag. Fall back within the caller's build budget."""
    ssh = os.environ.get("COSMOSFORGE_UPSTREAM_SSH")
    helper = os.environ.get("COSMOSFORGE_UPSTREAM_TOKEN_HELPER")
    repository = os.environ.get("COSMOSFORGE_UPSTREAM_ACR_REPOSITORY")
    source = public_image(image)
    if not (ssh and helper and repository and source) or timeout < 5:
        return None
    from cosmosforge.core.images import builder

    budget = min(MAX_RELAY_SECONDS, timeout if preparation_budget else timeout / 2)
    deadline = monotonic() + budget
    key = hashlib.sha256(f"{repository}/{source}".encode()).hexdigest()[:32]
    root = config.SERVER_ROOT / "image-cache"
    root.mkdir(parents=True, exist_ok=True)
    log = output / "upstream-acr.log"
    log.parent.mkdir(parents=True, exist_ok=True)

    def remaining():
        return max(0, deadline - monotonic())

    with (root / f"upstream-{key}.lock").open("a") as lock, log.open("ab") as stream:
        while remaining():
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                sleep(min(0.25, remaining()))
        else:
            stream.write(b"Timed out waiting for an upstream image cache slot\n")
            return None

        record = root / f"upstream-{key}.json"
        try:
            entry = json.loads(record.read_text()) if record.is_file() else {}
            local = entry.get("local")
            if local and ("@" in source or entry["expires"] > time()) and builder.cached(local):
                stream.write(f"Using local Singapore ACR cache for {source}: {local}\n".encode())
                return local
            stream.write(f"Preparing {source} through Singapore and ACR (budget {budget:.0f}s)\n".encode())
            stream.flush()
            host, path = repository.split("/", 1)
            credentials = subprocess.check_output(
                ["flock", "-w", "10", str(Path(helper).with_name("token.lock")), helper, "token", path],
                stderr=stream, timeout=min(remaining(), 25))
            token = json.loads(credentials)
            auth = base64.b64encode(f'{token["u"]}:{token["p"]}'.encode()).decode()
            docker_config = json.dumps({"auths": {host: {"auth": auth}}})
            relay_auth = json.dumps({"auths": {host: {"registrytoken": token["bearer"]}}})
            relay = os.environ.get("COSMOSFORGE_UPSTREAM_RELAY", "cf-upstream-relay")
            command = shlex.join([relay, source, repository, str(max(1, int(remaining()) - 2))])
            ssh_command = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=5"]
            if ssh_config := os.environ.get("COSMOSFORGE_UPSTREAM_SSH_CONFIG"):
                ssh_command.extend(["-F", ssh_config])
            remote = subprocess.check_output(
                [*ssh_command, ssh, command],
                input=relay_auth.encode(), stderr=stream, timeout=remaining()).decode().strip()
            if not re.fullmatch(re.escape(repository) + r":[a-f0-9]{64}", remote):
                raise ValueError("Invalid image reference returned by relay")
            local = "cf-base-upstream-" + remote.rsplit(":", 1)[1] + ":v1"
            with builder.build_lock(local.removesuffix(":v1")):
                if not builder.cached(local):
                    with TemporaryDirectory(prefix="cf-upstream-auth-") as directory:
                        path = Path(directory) / "config.json"
                        path.touch(mode=0o600)
                        path.write_text(docker_config)
                        builder.run(["docker", "--config", directory, "pull", "--platform=linux/amd64", remote],
                                    log, env=builder.clean_env(), timeout=remaining())
                    builder.run(["docker", "tag", remote, local], log, timeout=remaining())
                    try:
                        builder.run(["docker", "image", "rm", remote], log, timeout=remaining())
                    except (RuntimeError, subprocess.SubprocessError):
                        pass
            temporary = record.with_suffix(".tmp")
            temporary.write_text(json.dumps({"local": local, "expires": time() + 1800}))
            temporary.replace(record)
            stream.write(f"Loaded {source} through Singapore and ACR as {local}\n".encode())
            return local
        except (OSError, KeyError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
            stream.write(f"Singapore ACR path failed ({type(error).__name__}); using the existing path\n".encode())
            return None
