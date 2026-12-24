"""Request metadata shared by the SDK transport and CLI."""

import importlib.metadata
import os
from collections.abc import Collection

import httpx2

try:
  SDK_VERSION = importlib.metadata.version("trajectory-sdk")
except importlib.metadata.PackageNotFoundError:
  # Vendored or source-tree copies have no installed distribution metadata.
  SDK_VERSION = "unknown"

SDK_USER_AGENT = f"trajectory-sdk/{SDK_VERSION}"
_AGENT_MARKERS = {
  "amp": ("AMP_THREAD_ID",),
  "codex": ("CODEX_THREAD_ID", "CODEX_SANDBOX", "CODEX_CI"),
  "claude-code": ("CLAUDECODE", "CLAUDE_CODE"),
  "cursor": ("CURSOR_AGENT",),
  "gemini-cli": ("GEMINI_CLI",),
  "opencode": ("OPENCODE",),
  "copilot": ("COPILOT_AGENT",),
  "cline": ("CLINE_ACTIVE",),
}
_KNOWN_AGENTS = _AGENT_MARKERS.keys() | {"chatgpt", "claude-desktop", "windsurf"}
_FALSE_VALUES = {"", "0", "false", "no", "off"}


def get_user_agent(http_client: httpx2.Client | None) -> str:
  """Preserve a custom User-Agent supplied on the underlying HTTP client."""
  if http_client is not None:
    user_agent = http_client.headers.get("User-Agent")
    if user_agent is not None and user_agent != f"python-httpx2/{httpx2.__version__}":
      return user_agent
  return SDK_USER_AGENT


def build_client_hints(*, cli: bool = False) -> dict[str, str]:
  """Send fixed labels only, never session IDs or arbitrary environment values."""

  def enabled(name: str) -> bool:
    return os.environ.get(name, "").strip().lower() not in _FALSE_VALUES

  if enabled("TRAJECTORY_DISABLE_TELEMETRY") or enabled("DO_NOT_TRACK"):
    return {}

  hints = {
    "Trajectory-Client": "cli" if cli else "python_sdk",
    "Trajectory-CI": "1" if enabled("CI") else "0",
  }
  declared = os.environ.get("AI_AGENT", "").strip().lower()
  declared = declared.replace("_", "-").replace(" ", "-")
  if declared in _KNOWN_AGENTS:
    return {**hints, "Trajectory-Agent": declared, "Trajectory-Agent-Source": "declared"}
  if os.environ.get("AGENT") == "amp":
    detected = "amp"
  elif os.environ.get("CURSOR_EXTENSION_HOST_ROLE") == "agent-exec":
    detected = "cursor"
  else:
    detected = next(
      (name for name, markers in _AGENT_MARKERS.items() if any(map(enabled, markers))), None
    )
  if detected:
    return {**hints, "Trajectory-Agent": detected, "Trajectory-Agent-Source": "environment"}
  if declared not in _FALSE_VALUES:
    return {**hints, "Trajectory-Agent": "unknown", "Trajectory-Agent-Source": "declared"}
  return hints


def apply_client_hints(
  headers: httpx2.Headers, hints: dict[str, str], omitted_headers: Collection[str] = ()
) -> None:
  # A custom User-Agent identifies another client, such as an MCP server.
  if headers.get("User-Agent") != SDK_USER_AGENT:
    return
  override_agent = "Trajectory-Agent" in headers or "trajectory-agent" in omitted_headers
  for name, value in hints.items():
    if name == "Trajectory-Agent-Source" and override_agent:
      continue
    if name.lower() not in omitted_headers:
      headers.setdefault(name, value)
