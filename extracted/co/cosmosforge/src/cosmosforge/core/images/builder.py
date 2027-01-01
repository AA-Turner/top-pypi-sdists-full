"""Build only on cache misses; retry downloads without retrying agent execution."""

import fcntl
import logging
import os
import re
import shutil
import subprocess
import tempfile
from contextlib import contextmanager, nullcontext, suppress
from pathlib import Path
from time import monotonic, sleep
from urllib.parse import urlsplit

from cosmosforge import config
from cosmosforge.core.environment.download_proxy import FALLBACK_PROXY, configure_client
from cosmosforge.core.environment.mirror_task import (
    VISION_CACHE_CONTEXT,
    _hf_endpoint,
    _mirror_values,
    _ubuntu_apt_mirror,
    _pytorch_endpoint,
    vision_cache,
)
from cosmosforge.core.images.policy.dependencies import (
    BuildDependencyConflict as BuildDependencyConflict,
    BuildDependencyError,
    DockerfileLimitError,
    dependency_error,
)
from cosmosforge.core.images.policy.gpu import UnsupportedGPUError, monitored_run
from cosmosforge.core.images.policy.recovery import ImageInfrastructureError, package_transport, transient
from cosmosforge.core.images.policy.repeated import RouteFailure, route_failure
from cosmosforge.core.images.upstream import acr, dockerfile as upstream_dockerfile
from cosmosforge.core.images.upstream.client import isolated_client


def _build_proxy_args(context):
    """Route explicit PyTorch downloads through the relay before they stall."""
    dockerfile = Path(context) / "Dockerfile"
    if not dockerfile.is_file() or not re.search(
            r"https?://download(?:-r2)?\.pytorch\.org(?:/|\b)", dockerfile.read_text()):
        return []
    url = fallback_proxy()
    if not url:
        return []
    registry, pypi, npm, apt = _mirror_values()
    bypass = ["localhost", "127.0.0.1", "::1"]
    for value in (registry, pypi, npm, apt, _ubuntu_apt_mirror(),
                  os.environ.get("COSMOSFORGE_APK_MIRROR", "mirrors.aliyun.com"),
                  _hf_endpoint(), _pytorch_endpoint(),
                  os.environ.get("COSMOSFORGE_PYPI_FALLBACK_MIRROR", "https://mirrors.aliyun.com/pypi/simple")):
        hostname = urlsplit(value if "://" in value else "https://" + value).hostname
        if hostname:
            bypass.append(hostname)
    args = ["--network=host"]
    for name in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"):
        args.extend(["--build-arg", name + "=" + url])
    for name in ("NO_PROXY", "no_proxy"):
        args.extend(["--build-arg", name + "=" + ",".join(bypass)])
    return args


def run(args, log, *, env=None, timeout=1200, retry_transient=False, export_deadline=None):
    from cosmosforge.core.images.remote import telemetry

    verb = args[3] if args[:2] == ["docker", "--config"] else next(iter(args[1:2]), "")
    if args[:3] == ["docker", "buildx", "build"]:
        verb = "build"
    pull = args[0] == "docker" and verb == "pull"
    label = {"build": "Building image", "pull": "Pulling image",
             "load": "Loading image", "save": "Exporting image",
             "push": "Publishing to registry"}.get(verb)
    if args[:2] == ["skopeo", "copy"] and log.name.startswith("pull-"):
        label = "Pulling image"
    if label is None:
        return _run(args, log, env=env, timeout=timeout, retry_transient=retry_transient)
    client = isolated_client(env) if verb == "build" else nullcontext(env)
    with telemetry.track(), telemetry.phase(label, log), client as execution_env:
        return _run(args, log, env=execution_env, timeout=timeout, retry_transient=retry_transient,
                    pull_progress=pull and telemetry.active(), export_deadline=export_deadline)


def _run(args, log, *, env, timeout, retry_transient, pull_progress=False, export_deadline=None):
    log.parent.mkdir(parents=True, exist_ok=True)
    deadline = monotonic() + timeout
    is_build = args[:2] == ["docker", "build"] or args[:3] == ["docker", "buildx", "build"]
    retry_transient = retry_transient or is_build or args[:2] in (
        ["docker", "pull"], ["docker", "push"], ["docker", "load"])
    if is_build:
        if os.environ.get("COSMOSFORGE_LOCAL_SERVICE") == "1":
            dockerfile = Path(args[args.index("-f") + 1]) if "-f" in args else Path(args[-1]) / "Dockerfile"
            if dockerfile.is_file():
                # Record the actual input, including mirror/fallback rewrites.
                with suppress(OSError):
                    shutil.copyfile(dockerfile, log.with_suffix(".Dockerfile"))
        args = [*args[:2], "--progress=plain", *args[2:]] if args[1] == "build" else [
            *args[:3], "--progress=plain", *args[3:]]
        # Keep detached build clients discoverable by attempt cancellation even
        # when the overseas fallback uses the original upload as its context.
        args = [*args[:-1], "--build-arg", f"COSMOSFORGE_BUILD_LOG={log.resolve()}", args[-1]]
    from cosmosforge.core.images.remote import telemetry

    for attempt in range(3):
        phase = (telemetry.phase("Pulling image" if pull_progress else "Building image", log)
                 if attempt and (is_build or pull_progress) else suppress())
        with phase, log.open("a+b") as stream:
            offset = stream.tell()
            try:
                remaining = max(0, deadline - monotonic())
                if is_build:
                    extra = {"export_deadline": export_deadline} if export_deadline is not None else {}
                    proc = monitored_run(args, log, stream, env=env, timeout=remaining, **extra)
                elif pull_progress:
                    from cosmosforge.core.images.remote.pull_progress import docker_pull

                    proc = docker_pull(args, stream, env=env, timeout=remaining)
                else:
                    proc = subprocess.run(args, stdout=stream, stderr=subprocess.STDOUT,
                                          env=env, timeout=remaining, check=False)
            except subprocess.TimeoutExpired as exc:
                raise BuildTimeout(args, max(timeout, exc.timeout), log) from None
            if not proc.returncode:
                return
            stream.seek(max(offset, stream.seek(0, os.SEEK_END) - 65536))
            tail = stream.read()
            lost_job = transient(tail) or (
                log.name == "build-overseas.log" and b"pip" in tail and package_transport(tail))
            if is_build and not lost_job:
                output = tail.decode(errors="replace")
                if re.search(r"Non-parseable POM.*unexpected markup <!d", output, re.I):
                    hosts = set(re.findall(r"download from https?://([A-Za-z0-9.-]+)[^\s]*\.pom", output))
                    endpoint = ", ".join(sorted(hosts)) or "unknown Maven repository"
                    raise RuntimeError(f"Environment preparation failed: Maven received HTML in place of a POM from {endpoint}; see {log}")
                if error := dependency_error(output, log) or route_failure(output, log):
                    raise error
        delay = 2 ** attempt
        if not retry_transient or not lost_job:
            raise RuntimeError(f"Environment preparation failed (exit {proc.returncode}); see {log}")
        if attempt == 2 or deadline - monotonic() <= delay:
            raise ImageInfrastructureError(f"Image infrastructure unavailable; see {log}")
        with log.open("ab") as stream:
            stream.write(f"\nRetrying transient image failure in {delay}s (attempt {attempt + 2}/3)\n".encode())
        sleep(delay)


class BuildTimeout(subprocess.TimeoutExpired):
    def __init__(self, args, timeout, log):
        super().__init__(args, timeout)
        self.log = log

    def __str__(self):
        return f"Environment preparation timed out after {self.timeout:.0f}s; see {self.log}"


def cached(image, *, env=None):
    args = ["docker", "image", "inspect", image]
    # Metadata requests must not queue behind build-context uploads on the
    # same SSH connection. The alternate endpoint must reach the same daemon.
    if env and env.get("COSMOSFORGE_DOCKER_INSPECT_HOST"):
        env = {**env, "DOCKER_HOST": env["COSMOSFORGE_DOCKER_INSPECT_HOST"]}
    endpoint = (os.environ if env is None else env).get("DOCKER_HOST", "default Docker context")
    for attempt, timeout in enumerate((20, 40, 60)):
        try:
            result = subprocess.run(args, stdout=subprocess.DEVNULL,
                                    stderr=subprocess.PIPE, timeout=timeout, env=env)
        except subprocess.TimeoutExpired:
            logging.getLogger(__name__).warning(
                "Image inspection timed out: image=%s endpoint=%s attempt=%s timeout=%ss",
                image, endpoint, attempt + 1, timeout)
            if attempt == 2:
                raise
        else:
            if result.returncode == 0:
                return True
            error = (result.stderr or b"").decode(errors="replace").strip()
            if re.search(r"(?im)^(?:Error(?: response from daemon)?: )?No such (?:image|object):", error):
                return False
            logging.getLogger(__name__).warning(
                "Image inspection failed: image=%s endpoint=%s attempt=%s error=%s",
                image, endpoint, attempt + 1, error[-2000:])
            if attempt == 2:
                raise RuntimeError(f"Docker image inspection failed for {image} on {endpoint}: {error[-2000:]}")
        sleep(2 ** attempt)


@contextmanager
def build_lock(identity):
    root = config.SERVER_ROOT / "image-cache"
    root.mkdir(parents=True, exist_ok=True)
    with (root / (identity + ".lock")).open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield root


def clean_env():
    return {key: value for key, value in os.environ.items()
            if key.lower() not in {"http_proxy", "https_proxy", "all_proxy", "no_proxy"}}


def fallback_proxy():
    owner = os.environ.get("COSMOSFORGE_BUILD_OWNER")
    configured = os.environ.get("COSMOSFORGE_TRUSTED_BUILD_OWNERS", "").strip()
    # An empty allow-list means fallback is enabled for every owner. Operators
    # can retain a restricted policy by setting a comma-separated allow-list.
    allowed = {name.strip() for name in configured.split(",") if name.strip()}
    if owner is not None and allowed and owner not in allowed:
        return ""
    return os.environ.get("COSMOSFORGE_FALLBACK_PROXY", FALLBACK_PROXY)


def pull_local(image, original, output, timeout):
    """Use the configured daemon, including its registry mirrors."""
    if cached(image):
        return
    deadline = monotonic() + timeout
    candidates = list(dict.fromkeys((image, original)))
    for index, source in enumerate(candidates):
        log = output / ("pull-mirrors.log" if source != original else "pull-upstream.log")
        remaining = max(0, deadline - monotonic())
        budget = remaining / 2 if index + 1 < len(candidates) else remaining
        try:
            if not cached(source):
                run(["docker", "pull", source], log, timeout=budget)
        except (RuntimeError, subprocess.TimeoutExpired):
            if index + 1 < len(candidates):
                continue
            raise RuntimeError(f"Could not pull {image}; see the pull logs in {output}") from None
        if source != image:
            run(["docker", "tag", source, image], output / "tag.log",
                timeout=max(0, deadline - monotonic()))
        return


def pull(image, mirror, output, timeout=1200, *, prefer_relay=True):
    """Return the local reference that Docker can use after loading the archive."""
    if cached(image):
        return image
    local_ref = image
    if "@" in image:
        # Keep the pinned manifest on the source. Docker archives accept tags
        # only, and loading one does not restore the registry's RepoDigests.
        digest = image.rsplit("@", 1)[1]
        if not re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
            raise ValueError("Expected a sha256 digest in the prebuilt image reference")
        local_ref = f"cf-base-pinned-{digest.split(':')[1]}:v1"
        if not mirror.endswith("@" + digest):
            mirror = image
    output.mkdir(parents=True, exist_ok=True)
    if prefer_relay:
        started = monotonic()
        if local := acr.fetch(image, output, timeout):
            if "@" in image:
                return local
            run(["docker", "tag", local, image], output / "tag.log",
                timeout=max(0, timeout - (monotonic() - started)))
            return image
        timeout = max(0, timeout - (monotonic() - started))
    with tempfile.TemporaryDirectory(dir=output) as temporary:
        archive = Path(temporary) / "image.tar"
        deadline = monotonic() + timeout
        for mode, source in (("mirrors", mirror), ("overseas", image)):
            env = clean_env()
            if mode == "overseas":
                url = fallback_proxy()
                if not url:
                    raise RuntimeError(f"Mirror pull failed and overseas fallback is disabled; see {output}")
                env.update(HTTP_PROXY=url, HTTPS_PROXY=url)
            remaining = deadline - monotonic()
            if remaining <= 0:
                raise BuildTimeout(["skopeo", "copy"], timeout, output / "pull-mirrors.log")
            budget = remaining / 2 if mode == "mirrors" and fallback_proxy() else remaining
            try:
                run(["skopeo", "copy", "--override-os", "linux", "--override-arch", "amd64",
                     "docker://" + source, f"docker-archive:{archive}:{local_ref}"],
                    output / f"pull-{mode}.log", env=env, timeout=budget)
                run(["docker", "load", "-i", str(archive)], output / "load.log", timeout=max(0, deadline - monotonic()))
                return local_ref
            except (RuntimeError, subprocess.TimeoutExpired):
                if mode == "overseas":
                    raise
                archive.unlink(missing_ok=True)


def build(original, mirrored, image, output, timeout=1200, *, local_contexts=()):
    deadline = monotonic() + timeout
    output.mkdir(parents=True, exist_ok=True)
    if cached(image):
        return
    env = clean_env()
    url = fallback_proxy()
    # A cold fallback can repeat dependency installation and image export.
    reserve = min(timeout / 2, 1200) if url else 0
    # Avoid inheriting client-level proxy defaults into the domestic attempt.
    with tempfile.TemporaryDirectory(prefix="cf-build-client-") as temporary:
        source = Path(os.environ.get("DOCKER_CONFIG", Path.home() / ".docker"))
        configure_client(source, Path(temporary))
        env["DOCKER_CONFIG"] = temporary
        proxy_args = _build_proxy_args(mirrored)
        context_args = [part for name in local_contexts for part in ("--build-context", f"{name}={mirrored}")]
        dockerfile = Path(mirrored) / "Dockerfile"
        cache = vision_cache()
        if cache and dockerfile.is_file() and f"from={VISION_CACHE_CONTEXT}," in dockerfile.read_text():
            context_args.extend(["--build-context", f"{VISION_CACHE_CONTEXT}={cache}"])
        args = ["docker", "build", "--platform=linux/amd64", *proxy_args, *context_args]
        domestic_error = None
        domestic_deadline = deadline - reserve
        with tempfile.TemporaryDirectory(prefix="cf-upstream-dockerfile-") as directory:
            preferred = None
            if os.environ.get("COSMOSFORGE_UPSTREAM_SSH"):
                relay_deadline = min(domestic_deadline, monotonic() + acr.build_relay_budget(timeout))
                preferred = upstream_dockerfile.prepare(
                    original, mirrored, Path(directory) / "Dockerfile", output,
                    lambda: relay_deadline - monotonic())
            routes = [(dockerfile, "build-mirrors.log")]
            if preferred:
                routes.insert(0, (preferred, "build-upstream-acr.log"))
            for source_file, name in routes:
                log = output / name
                remaining = domestic_deadline - monotonic()
                if remaining <= 0:
                    break
                flags = ["--pull=false", "-f", str(source_file)] if source_file == preferred else []
                try:
                    run([*args, *flags, "-t", image, str(mirrored)], log, env=env,
                        timeout=remaining, export_deadline=deadline)
                    return
                except DockerfileLimitError:
                    original_file = Path(original) / "Dockerfile"
                    if original_file.is_file() and any(
                            len(line) > 65535 for line in original_file.read_bytes().splitlines()):
                        raise
                    domestic_error = None
                    continue
                except (UnsupportedGPUError, BuildDependencyError):
                    raise
                except (RuntimeError, subprocess.TimeoutExpired) as exc:
                    domestic_error = exc
                    if deadline <= monotonic():
                        raise
                # A pip failure after FROM does not require pulling another base.
                # Keep any prepared local FROM tags when changing the index.
                remaining = domestic_deadline - monotonic()
                if remaining > 15:
                    with tempfile.TemporaryDirectory(prefix="cf-pypi-fallback-") as alternate_dir:
                        alternate = upstream_dockerfile.alternate_pypi(mirrored, log, alternate_dir, dockerfile=source_file)
                        if alternate:
                            try:
                                run([*args, "--pull=false", "-f", str(alternate), "-t", image, str(mirrored)],
                                    output / "build-mirrors-pypi-fallback.log", env=env,
                                    timeout=remaining, export_deadline=deadline)
                                return
                            except DockerfileLimitError:
                                domestic_error = None
                                break
                            except (UnsupportedGPUError, BuildDependencyError):
                                raise
                            except (RuntimeError, subprocess.TimeoutExpired) as exc:
                                domestic_error = exc
                                if deadline <= monotonic():
                                    raise
                                break
                if source_file == preferred and upstream_dockerfile.failed_run(log):
                    break
        if not url:
            raise RuntimeError(f"Domestic build failed and overseas fallback is disabled; see {output}")
        builder = os.environ.get("COSMOSFORGE_FALLBACK_BUILDER", "cf-overseas")
        env.update(HTTP_PROXY=url, HTTPS_PROXY=url)
        # The dedicated builder uses host networking and its own registry proxy.
        # RUN downloads use the same loopback relay; task runtime networking stays unchanged.
        args = ["docker", "buildx", "build", "--builder", builder, "--load",
                "--platform=linux/amd64", "--network=host", "--allow=network.host"]
        for name in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"):
            args.extend(["--build-arg", name + "=" + url])
        for name in local_contexts:
            args.extend(["--build-context", f"{name}={original}"])
        try:
            run([*args, "-t", image, str(original)], output / "build-overseas.log",
                env=env, timeout=max(0, deadline - monotonic()), export_deadline=deadline)
        except BuildTimeout as exc:
            raise BuildTimeout(exc.cmd, timeout, exc.log) from exc
        except RouteFailure as exc:
            if confirmed := exc.confirmed(domestic_error):
                raise confirmed from exc
            raise
