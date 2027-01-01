from __future__ import annotations

import os
import re
from collections.abc import Callable, Mapping

# Mirrors crates/client/src/agent.rs and crates/api-types/src/agent.rs; keep the tables in step.
MARKERS: tuple[tuple[str, str], ...] = (
    ("AMP_CURRENT_THREAD_ID", "amp"),
    ("CODEBUDDY", "codebuddy"),
    ("CODEBUDDY_SESSION_ID", "codebuddy"),
    ("CLAUDECODE", "claude-code"),
    ("CLAUDE_CODE", "claude-code"),
    ("CLAUDE_CODE_ENTRYPOINT", "claude-code"),
    ("CLAUDE_CODE_SESSION_ID", "claude-code"),
    ("CURSOR_AGENT", "cursor"),
    ("CURSOR_SANDBOX", "cursor"),
    ("QWEN_CODE", "qwen-code"),
    ("GEMINI_CLI", "gemini-cli"),
    ("CODEX_THREAD_ID", "codex"),
    ("CODEX_SANDBOX", "codex"),
    ("CODEX_SANDBOX_NETWORK_DISABLED", "codex"),
    ("CODEX_CI", "codex"),
    ("ANTIGRAVITY_AGENT", "antigravity"),
    ("AUGMENT_AGENT", "augment"),
    ("CLINE_ACTIVE", "cline"),
    ("CLINE_TASK_ID", "cline"),
    ("ROO_CODE_TASK_ID", "roo-code"),
    ("CRUSH", "crush"),
    ("GROK_AGENT", "grok"),
    ("OZ_RUN_ID", "warp"),
    ("KIRO_AGENT_PATH", "kiro"),
    ("FIREBENDER_TERMINAL", "firebender"),
    ("TRAE_AI_SHELL_ID", "trae"),
    ("GOOSE_TERMINAL", "goose"),
    ("OPENCODE_CLIENT", "opencode"),
    ("OPENCODE_PID", "opencode"),
    ("OPENCODE_BIN_PATH", "opencode"),
    ("OPENCODE_SERVER", "opencode"),
    ("COPILOT_AGENT_SESSION_ID", "github-copilot"),
    ("COPILOT_AGENT_JOB_ID", "github-copilot"),
    ("COPILOT_AGENT", "github-copilot"),
    ("COPILOT_CLI", "github-copilot"),
    ("COPILOT_MODEL", "github-copilot"),
    ("COPILOT_ALLOW_ALL", "github-copilot"),
)

SESSIONS: tuple[str, ...] = (
    "SAILFORK_SESSION",
    "AMP_CURRENT_THREAD_ID",
    "CODEBUDDY_SESSION_ID",
    "CLAUDE_CODE_SESSION_ID",
    "CODEX_THREAD_ID",
    "CLINE_TASK_ID",
    "ROO_CODE_TASK_ID",
    "COPILOT_AGENT_SESSION_ID",
    "OZ_RUN_ID",
    "TRAE_AI_SHELL_ID",
)

BRANDS: tuple[tuple[str, str], ...] = (
    ("claudecode", "claude-code"),
    ("claudecli", "claude-code"),
    ("codebuddy", "codebuddy"),
    ("cursor", "cursor"),
    ("codex", "codex"),
    ("qwen", "qwen-code"),
    ("gemini", "gemini-cli"),
    ("copilot", "github-copilot"),
    ("windsurf", "windsurf"),
    ("codeium", "windsurf"),
    ("roocode", "roo-code"),
    ("roocline", "roo-code"),
    ("cline", "cline"),
    ("opencode", "opencode"),
    ("antigravity", "antigravity"),
    ("augment", "augment"),
    ("auggie", "augment"),
    ("firebender", "firebender"),
    ("openhands", "openhands"),
    ("devin", "devin"),
    ("claude", "claude"),
)

FIRST_WORDS: dict[str, str] = {
    "amp": "amp",
    "ampcode": "amp",
    "goose": "goose",
    "crush": "crush",
    "kiro": "kiro",
    "aider": "aider",
    "warp": "warp",
    "zed": "zed",
    "trae": "trae",
    "grok": "grok",
    "continue": "continue",
    "replit": "replit",
    "jules": "jules",
    "vscode": "vscode",
}

_OFF = {"", "0", "none", "false", "off", "no", "null"}
_ON = {"1", "true", "yes", "on"}
_VERSION_SEP = re.compile(r"[ /@_-]v?\d")


def _unversioned(raw: str) -> str:
    found = _VERSION_SEP.search(raw)
    return raw[: found.start()].rstrip() if found else raw


def known_agent(raw: str) -> str | None:
    name = _unversioned(raw.strip())
    key = "".join(c.lower() for c in name if c.isascii() and c.isalnum())
    for brand, agent in BRANDS:
        if brand in key:
            return agent
    if key == "visualstudiocode":
        return "vscode"
    first = re.split(r"[^A-Za-z0-9]", name, maxsplit=1)[0].lower()
    return FIRST_WORDS.get(first)


def canonical_agent(raw: str) -> str | None:
    raw = raw.strip()
    lower = raw.lower()
    if lower in _OFF:
        return None
    if lower in _ON:
        return "agent"
    known = known_agent(raw)
    if known:
        return known
    slug = ""
    for c in _unversioned(raw):
        c = c.lower()
        if c.isascii() and (c.isalnum() or c in "._"):
            slug += c
        elif slug and not slug.endswith("-"):
            slug += "-"
    slug = slug[:64].rstrip("-")
    return slug or "agent"


Getter = Callable[[str], str | None]


def detect_agent(get: Getter, devin: bool) -> str | None:
    declared = get("SAILFORK_AGENT")
    if declared is not None:
        return canonical_agent(declared)

    def present(name: str) -> str | None:
        value = (get(name) or "").strip()
        return None if value.lower() in {"", "0", "false"} else value

    for var, agent in MARKERS:
        if present(var) is not None:
            return agent
    if present("CURSOR_EXTENSION_HOST_ROLE") == "agent-exec":
        return "cursor"
    if present("OPENCODE") == "1":
        return "opencode"
    if "AmazonQ-For-CLI" in (present("AWS_EXECUTION_ENV") or ""):
        return "amazon-q"
    if devin:
        return "devin"
    ai_agent = present("AI_AGENT")
    if ai_agent is not None:
        return canonical_agent(ai_agent)
    plain = present("AGENT")
    return known_agent(plain) if plain is not None else None


def detect_session(get: Getter) -> str | None:
    for name in SESSIONS:
        raw = get(name)
        if raw is None:
            continue
        cleaned = "".join(c for c in raw if c.isascii() and (c.isalnum() or c in "-_.:"))[:128]
        if cleaned:
            return cleaned
    return None


def agent_headers(env: Mapping[str, str] | None = None) -> dict[str, str]:
    source = os.environ if env is None else env
    agent = detect_agent(source.get, os.path.exists("/opt/.devin") if env is None else False)
    if agent is None:
        return {}
    headers = {"x-sailfork-agent": agent}
    session = detect_session(source.get)
    if session is not None:
        headers["x-sailfork-session"] = session
    return headers
