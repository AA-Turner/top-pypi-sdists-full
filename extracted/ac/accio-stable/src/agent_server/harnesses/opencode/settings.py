from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any, Mapping

from agent_server.types import harness as HarnessType
from agent_server.utils.process import read_settings


def compile_settings(
    settings: HarnessType.StandardSettings, model_id: str | None,
    environment: Mapping[str, str],
) -> tuple[dict[str, Any], dict[str, str]]:
    """Compile OpenCode 2.x settings before allocating Session resources."""
    if model_id is None:
        raise ValueError("OpenCode standard settings require model.provider.model_id")
    native: dict[str, Any] = {}
    env: dict[str, str] = {}
    permissions = [
        {"action": tool, "resource": "*", "effect": "allow" if enabled else "deny"}
        for enabled, tool in ((settings.subagents, "subagent"),
                              (settings.web_search, "websearch"),
                              (settings.web_fetch, "webfetch"))
        if enabled is not None
    ]
    if permissions:
        native["permissions"] = permissions
    if settings.auto_compact is not None:
        native["compaction"] = {"auto": settings.auto_compact}
    context = settings.max_context_tokens
    window = settings.auto_compact_window_tokens
    percent = settings.auto_compact_threshold_percent
    if (window is not None or percent is not None) and context is None:
        raise ValueError("OpenCode compaction window/threshold requires max_context_tokens")
    if context is not None:
        limit = {"context": context}
        if window is not None or percent is not None:
            effective = min(context, window) if window is not None else context
            limit["input"] = effective
            # V2 calculateCeiling() reserves 15%, with a 16K floor for
            # windows >=32K. A standard percentage may only move it earlier.
            target = effective - max(effective * 15 // 100, 16000 if effective >= 32000 else 0)
            if percent is not None:
                target = min(target, effective * percent // 100)
            if target <= 0:
                raise ValueError(
                    "OpenCode compaction threshold leaves no input budget"
                )
            native.setdefault("compaction", {})["buffer"] = effective - target
        native["providers"] = {"model-proxy": {"models": {model_id: {"limit": limit}}}}
    if "OPENCODE_DISABLE_AUTOCOMPACT" in environment:
        raise ValueError("OpenCode 2.x does not support OPENCODE_DISABLE_AUTOCOMPACT; use standard.auto_compact")
    return native, env


def _bind_file_references(value: Any, base: Path) -> Any:
    if isinstance(value, str):
        def bind(match: re.Match) -> str:
            reference = match.group(1)
            if reference.startswith(("/", "~/")):
                return match.group(0)
            return "{file:%s}" % os.path.abspath(base / reference)

        return re.sub(r"\{file:([^{}]+)\}", bind, value)
    if isinstance(value, dict):
        return {key: _bind_file_references(item, base) for key, item in value.items()}
    if isinstance(value, list):
        return [_bind_file_references(item, base) for item in value]
    return value


def _bind_plugin(plugin: Any, base: Path) -> Any:
    spec = plugin.get("package") if isinstance(plugin, dict) else plugin
    if not isinstance(spec, str) or not (spec.startswith(".") or os.path.isabs(spec)):
        return plugin
    target = Path(os.path.abspath(base / spec)).as_uri()
    return {**plugin, "package": target} if isinstance(plugin, dict) else target


def load_settings(settings: HarnessType.HarnessSettings) -> dict[str, Any]:
    """Bind file-origin references before writing the managed configuration."""
    if isinstance(settings, Mapping):
        return dict(settings)
    native = _bind_file_references(read_settings(settings), settings.parent)
    if isinstance(native.get("plugins"), list):
        native["plugins"] = [_bind_plugin(plugin, settings.parent) for plugin in native["plugins"]]
    return native
