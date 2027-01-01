"""Compile portable settings before Session resources are allocated."""
from agent_server.types.harness import JSONValue, StandardSettings


def compile_settings(settings: StandardSettings) -> tuple[dict[str, JSONValue], dict[str, str]]:
    native: dict[str, JSONValue] = {}
    env: dict[str, str] = {}
    permissions: dict[str, list[str]] = {"allow": [], "deny": []}
    for enabled, tool in (
        (settings.subagents, "Agent"),
        (settings.web_search, "WebSearch"),
        (settings.web_fetch, "WebFetch"),
    ):
        if enabled is not None:
            permissions["allow" if enabled else "deny"].append(tool)
    if any(permissions.values()):
        native["permissions"] = {key: list[JSONValue](value) for key, value in permissions.items() if value}
    if settings.max_context_tokens is not None:
        env["CLAUDE_CODE_MAX_CONTEXT_TOKENS"] = str(settings.max_context_tokens)
    if settings.auto_compact is not None:
        native["autoCompactEnabled"] = settings.auto_compact
        env["DISABLE_AUTO_COMPACT"] = "0" if settings.auto_compact else "1"
        if settings.auto_compact:
            env["DISABLE_COMPACT"] = "0"
    if settings.auto_compact_window_tokens is not None:
        window = settings.auto_compact_window_tokens
        if not 100_000 <= window <= 1_000_000:
            raise ValueError("Claude Code auto_compact_window_tokens must be between 100000 and 1000000")
        native["autoCompactWindow"] = window
        env["CLAUDE_CODE_AUTO_COMPACT_WINDOW"] = str(window)
    if settings.auto_compact_threshold_percent is not None:
        env["CLAUDE_AUTOCOMPACT_PCT_OVERRIDE"] = str(settings.auto_compact_threshold_percent)
    return native, env
