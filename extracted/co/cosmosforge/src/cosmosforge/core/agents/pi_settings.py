"""Configure Harbor's Pi agent against managed model endpoints."""

import os
from pathlib import Path

import toml

from cosmosforge.core.agents import PI
from cosmosforge.core.providers.qwen import QWEN_MODEL


def settings(output, model, proxy_url=None, *, client_key=None):
    if model == QWEN_MODEL:
        if not proxy_url or not client_key:
            raise ValueError("Qwen requires a managed Chat Completions bridge")
        endpoint, key = proxy_url, client_key
        options = {"model_api": "openai-completions", "reasoning_effort": "off"}
    else:
        from cosmosforge.core.environment.harbor_settings import _codex_config

        native = toml.load(_codex_config(output, model, proxy_url))
        provider = native["model_providers"][native["model_provider"]]
        # Pi appends /responses to its base URL, just as Codex does.
        endpoint = proxy_url if client_key is not None else provider["base_url"]
        key = client_key if client_key is not None else "${" + provider["env_key"] + "}"
        options = {"model_api": "openai-responses"}
    return {"import_path": PI, "kwargs": {"version": "0.85.1", "base_url": endpoint, **options},
            "env": {"OPENAI_API_KEY": key}}


def overlays(output):
    from cosmosforge.core.environment.harbor_settings import docker_overlays, readonly_bind, write_overlay

    result = docker_overlays(output, binary=False)
    if configured := os.environ.get("COSMOSFORGE_PI_RUNTIME"):
        runtime = Path(configured).resolve()
        if not all(os.access(runtime / "bin" / name, os.X_OK) for name in ("node", "pi")):
            raise ValueError(f"Pi runtime requires executable bin/node and bin/pi: {runtime}")
        volumes = [readonly_bind(runtime, "/opt/cosmosforge-pi")]
        result.append(write_overlay(output, "pi-runtime", {"services": {"main": {"volumes": volumes}}}))
    return result
