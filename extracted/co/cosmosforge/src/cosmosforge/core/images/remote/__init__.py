"""Build task images on an operator-owned Docker engine."""

import subprocess

from cosmosforge.core.images import builder
from cosmosforge.core.images.policy.recovery import ImageInfrastructureError, transient


def engine_env(host, *, base=None, inspect_host=None):
    if not isinstance(host, str) or not host.startswith(("ssh://", "unix:///")):
        raise ValueError("Remote image builds require an operator-configured Docker tunnel")
    env = dict(builder.clean_env() if base is None else base)
    for key in ("DOCKER_CONTEXT", "BUILDX_BUILDER", "BUILDKIT_HOST"):
        env.pop(key, None)
    env["DOCKER_HOST"] = host
    env.pop("COSMOSFORGE_DOCKER_INSPECT_HOST", None)
    if inspect_host is not None:
        if not isinstance(inspect_host, str) or not inspect_host.startswith(("ssh://", "unix:///")):
            raise ValueError("Remote image inspection requires an operator-configured Docker tunnel")
        env["COSMOSFORGE_DOCKER_INSPECT_HOST"] = inspect_host
    # Use the builder's network for upstream registry token requests as well as
    # the image layers. The BuildKit client runs on the API worker.
    env["BUILDKIT_NO_CLIENT_TOKEN"] = "1"
    return env


def build(context, image, output, timeout, env, *, local_contexts=()):
    extra = [part for name in local_contexts for part in ("--build-context", f"{name}={context}")]
    args = ["docker", "build", "--platform=linux/amd64", "--pull=false", *extra, "-t", image, str(context)]
    builder.run(args, output / "build-remote.log", env=env, timeout=timeout)


def pull(image, output, timeout, env):
    builder.run(["docker", "pull", "--platform=linux/amd64", image],
                output / "pull-remote.log", env=env, timeout=timeout)


def exists(image, env):
    try:
        return builder.cached(image, env=env)
    except subprocess.TimeoutExpired as exc:
        raise ImageInfrastructureError(f"Remote image inspection timed out: {image}") from exc
    except RuntimeError as exc:
        if transient(str(exc).encode()):
            raise ImageInfrastructureError(str(exc)) from exc
        raise
