"""Prepare local Accio Work plugins and bind the installed instances to an Agent."""

from __future__ import annotations

import asyncio
import json
import re
import sys
import time
from pathlib import Path
from urllib.parse import quote

import httpx

_MANIFEST_FIELD = re.compile(r"[A-Za-z0-9][A-Za-z0-9._@+/-]{0,127}")
_BINDINGS = "/plugins/referenced"


def local_plugins(paths: list[str]) -> dict[str, tuple[Path, str]]:
    plugins = {}
    for index, value in enumerate(paths):
        path = Path(value)
        try:
            manifest = json.loads((path / "plugin.json").read_text(encoding="utf-8"))
            name, version = manifest["name"], manifest["version"]
        except (OSError, ValueError, KeyError, TypeError):
            raise RuntimeError(f"Accio Work plugin entry {index} has no readable plugin.json") from None
        if not all(isinstance(field, str) and _MANIFEST_FIELD.fullmatch(field) for field in (name, version)):
            raise RuntimeError(f"Accio Work plugin entry {index} has an invalid name or version")
        if name in plugins:
            raise RuntimeError(f"Accio Work plugin {name} is declared more than once")
        plugins[name] = (path, version)
    return plugins


async def _request(client: httpx.AsyncClient, method: str, path: str, stage: str, **kwargs) -> dict:
    try:
        response = await client.request(method, path, **kwargs)
    except httpx.RequestError as exc:
        raise RuntimeError(f"Accio Work {stage} failed ({type(exc).__name__}): {exc}") from exc
    return _success(response, stage)


def _success(response: httpx.Response, stage: str) -> dict:
    try:
        payload = response.json()
    except ValueError as exc:
        raise RuntimeError(
            f"Accio Work {stage} returned invalid JSON (HTTP {response.status_code}): {exc}"
        ) from exc
    if not response.is_success or not isinstance(payload, dict) or payload.get("success") is not True:
        reason = {key: payload[key] for key in ("code", "error", "message", "errorCode", "errorMessage")
                  if key in payload} if isinstance(payload, dict) else {}
        raise RuntimeError(
            f"Accio Work {stage} did not confirm success (HTTP {response.status_code}): "
            f"{json.dumps(reason, ensure_ascii=False)}"
        )
    return payload


async def _installed(client: httpx.AsyncClient) -> list[dict]:
    # AW health may be ready before the plugin manager is registered.
    start = time.monotonic()
    requests = 0
    last_status = None
    phase = "request"
    try:
        async with asyncio.timeout(30):
            while True:
                phase = "request"
                requests += 1
                response = await client.get("/plugins/installed")
                last_status = response.status_code
                if last_status != 503:
                    phase = "response"
                    break
                phase = "backoff"
                await asyncio.sleep(0.2)
    except (TimeoutError, httpx.RequestError) as exc:
        raise RuntimeError(f"Accio Work plugin inventory is unavailable ({type(exc).__name__}): {exc}") from exc
    finally:
        print(json.dumps({"event": "accio_work_plugin_inventory", "phase": phase,
                          "requests": requests, "last_http_status": last_status,
                          "elapsed_seconds": time.monotonic() - start}), file=sys.stderr, flush=True)
    data = _success(response, "plugin inventory").get("data")
    if not isinstance(data, list) or any(not isinstance(item, dict) for item in data):
        raise RuntimeError("Accio Work returned an invalid plugin inventory")
    return data


def _verify_installed(inventory: list[dict], instance_id: str, version: str) -> None:
    matches = [item for item in inventory if item.get("id") == instance_id]
    if len(matches) == 1:
        plugin = matches[0]
        if (plugin.get("version") == version and plugin.get("status") == "installed"
                and plugin.get("enabled") is True):
            return
    raise RuntimeError(f"Accio Work plugin {instance_id} {version} is not uniquely installed and enabled")


async def install_plugins(client: httpx.AsyncClient, plugins: dict[str, tuple[Path, str]]) -> dict[str, str]:
    await _installed(client)
    installed = {}
    for name, (path, version) in plugins.items():
        result = await _request(client, "POST", "/plugins/install", f"install plugin {name} {version}",
                                json={"path": str(path)})
        instance_id = result.get("pluginId")
        if (not isinstance(instance_id, str) or not _MANIFEST_FIELD.fullmatch(instance_id)
                or instance_id in installed):
            raise RuntimeError(f"Accio Work plugin {name} {version} did not complete installation")
        _verify_installed(await _installed(client), instance_id, version)
        installed[instance_id] = version
    return installed


async def bind_plugins(client: httpx.AsyncClient, agent_id: str, plugins: dict[str, str]) -> None:
    for plugin_id in plugins:
        await _request(client, "PATCH", f"{_BINDINGS}/{quote(plugin_id, safe='')}", "bind plugin to Agent",
                       json={"agentId": agent_id, "pluginBindingVersion": 2, "enabled": True})
    await verify_plugins(client, agent_id, plugins)


async def verify_plugins(client: httpx.AsyncClient, agent_id: str, plugins: dict[str, str]) -> None:
    inventory = await _installed(client)
    for plugin_id, version in plugins.items():
        _verify_installed(inventory, plugin_id, version)
    response = await _request(client, "GET", _BINDINGS, "read Agent plugin bindings",
                              params={"agentId": agent_id, "pluginBindingVersion": "2"})
    data = response.get("data")
    if not isinstance(data, dict) or data.get("agentId") != agent_id:
        raise RuntimeError("Accio Work did not confirm Agent plugin bindings")
    bound = data.get("pluginIds")
    if not isinstance(bound, list) or any(plugin_id not in bound for plugin_id in plugins):
        raise RuntimeError("Accio Work did not confirm all requested plugin bindings")
