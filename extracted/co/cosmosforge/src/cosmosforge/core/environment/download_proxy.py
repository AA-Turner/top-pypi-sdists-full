"""Shared dependency proxy settings for isolated Harbor worker processes."""

import json
import os
import tempfile
from contextlib import contextmanager
from pathlib import Path


DEFAULT_PROXY = ""
FALLBACK_PROXY = "http://127.0.0.1:13128"
# urllib does not understand CIDR bypasses, so include the model bridge IP too.
DEFAULT_NO_PROXY = (
    "localhost,127.0.0.1,::1,172.17.0.1,10.0.0.0/8,172.16.0.0/12,"
    "192.168.0.0/16,host.docker.internal,.internal,api.deepseek.com"
)


def proxy_env() -> dict[str, str]:
    url = os.environ.get("COSMOSFORGE_DOWNLOAD_PROXY", DEFAULT_PROXY).strip()
    if not url:
        return {}
    bypass = os.environ.get("COSMOSFORGE_DOWNLOAD_NO_PROXY", DEFAULT_NO_PROXY)
    values = {"HTTP_PROXY": url, "HTTPS_PROXY": url, "NO_PROXY": bypass}
    return {**values, **{key.lower(): value for key, value in values.items()}}


@contextmanager
def download_proxy():
    """Give Docker builds a private client config, preserving registry credentials.

    Used only inside isolated task processes, never in the shared API server.
    Docker daemon pulls require the deployment's separate daemon proxy setting.
    """
    env = proxy_env()
    if not env:
        yield
        return
    original = os.environ.get("DOCKER_CONFIG")
    source = Path(original or Path.home() / ".docker")
    with tempfile.TemporaryDirectory(prefix="cosmosforge-docker-") as temporary:
        configure_client(source, Path(temporary), env)
        os.environ["DOCKER_CONFIG"] = temporary
        try:
            yield
        finally:
            if original is None:
                os.environ.pop("DOCKER_CONFIG", None)
            else:
                os.environ["DOCKER_CONFIG"] = original


def configure_client(source, target, env=None):
    """Keep Docker contexts, registry credentials and CLI plugins in a private config."""
    if source.is_dir():
        for item in source.iterdir():
            if item.name != "config.json":
                (target / item.name).symlink_to(item.resolve())
    original = source / "config.json"
    present = original.is_file() if env else original.exists()
    config = json.loads(original.read_text()) if present else {}
    if env:
        proxies = config.setdefault("proxies", {})
        values = {"httpProxy": env["HTTP_PROXY"], "httpsProxy": env["HTTPS_PROXY"], "noProxy": env["NO_PROXY"]}
        for host in set(proxies) | {"default"}:
            proxies[host] = values
    else:
        config.pop("proxies", None)
    path = target / "config.json"
    path.write_text(json.dumps(config))
    path.chmod(0o600)


def configure_task(data: dict) -> None:
    """Include agent and verifier environments without changing network policy."""
    for key, value in data.items():
        if isinstance(value, dict):
            if key == "environment":
                value.setdefault("env", {}).update(proxy_env())
            configure_task(value)
        elif isinstance(value, list):
            for item in value:
                if isinstance(item, dict):
                    configure_task(item)


def _with_proxy(values):
    if isinstance(values, list):
        values = dict(item.split("=", 1) if "=" in item else (item, None) for item in values)
    return {**values, **proxy_env()}


def configure_compose(data: dict) -> None:
    for service in data.get("services", {}).values():
        if not isinstance(service, dict):
            continue
        service["environment"] = _with_proxy(service.get("environment") or {})
        build = service.get("build")
        if isinstance(build, str):
            build = service["build"] = {"context": build}
        if isinstance(build, dict):
            build["args"] = _with_proxy(build.get("args") or {})
