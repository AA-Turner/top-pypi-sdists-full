"""The prefix of every Probe command a message tells an agent to run (T15).

`@latest` makes npx fetch the newest launcher instead of reusing a stale cached or local
`probe-research`. Copies that cannot import this: `probe.sdk.session_marker.AGENT_COMMAND`
(stdlib-only, vendored into the hooks) and the npm launcher's `lib/agent-command.js`;
tests/test_agent_command_pinned.py keeps them equal and fails on an unpinned spelling.
"""

from __future__ import annotations

AGENT_COMMAND = "npx -y probe-research@latest"
