# @scry.entry
# id: code.dashboard-address~92084c12
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:dashboard", "dashboard", "topic:settings", "settings",
#        "topic:links", "links", "scope:lib", "lib"]
# summary: >
#   The one place that says where this install's dashboard is. Every link
#   code builds (emails, pushes, plan pages, message links, prompts) reads
#   it. The setting is REFLECT_DASHBOARD_URL, in the environment or in
#   agent/runtime/reflect.env; unset, it is the configured tunnel address,
#   else the local dashboard. Also: dashboard host, dashboard base URL,
#   public URL, hardcoded host, links point at another dashboard.
# rationale: >
#   The originator's address was written into the published package, so
#   another install's links pointed at the originator's dashboard.
# applies: >
#   building a link to a dashboard page, moving the dashboard to another
#   address, debugging links that point at the wrong host or at 127.0.0.1
# seeded_questions:
#   - "How do I set the dashboard address?"
#   - "Why do my reflect links point at 127.0.0.1?"
#   - "REFLECT_DASHBOARD_URL setting"
# @scry.entry.end
"""Where this install's dashboard is."""
from __future__ import annotations

from pathlib import Path
from urllib.parse import urlsplit

from agent.lib import reflect_env
from agent.lib.root import resolve_project_root

SETTING = "REFLECT_DASHBOARD_URL"
LOCAL = "http://127.0.0.1:8790"


def dashboard_url(root: Path | None = None) -> str:
    """The dashboard's address, with no trailing slash.

    ``REFLECT_DASHBOARD_URL`` (environment, then reflect.env); else the
    tunnel address ``reflect console url`` calls public; else the local
    dashboard. Read at each call, so a change needs no restart.
    """
    root = Path(root) if root else resolve_project_root()
    value = reflect_env.get(SETTING, global_path=reflect_env.global_file(root))
    if not value:
        try:
            tunnel = root / "agent" / "secrets" / "cloudflare.tunnel.url"
            value = tunnel.read_text(encoding="utf-8").strip()
        except OSError:
            value = ""
    return (value or LOCAL).rstrip("/")


def dashboard_host(root: Path | None = None) -> str:
    """The host name in ``dashboard_url``, lower case."""
    return (urlsplit(dashboard_url(root)).hostname or "").lower()
