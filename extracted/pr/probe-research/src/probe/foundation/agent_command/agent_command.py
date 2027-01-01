"""The prefix of every Probe command a message tells an agent to run (T15).

`@latest` makes npx fetch the newest launcher instead of reusing a stale cached or local
`probe-research`. Copies that cannot import this: `probe.sdk.session_marker.AGENT_COMMAND`
(stdlib-only, vendored into the hooks) and the npm launcher's `lib/agent-command.js`;
tests/test_agent_command_pinned.py keeps them equal and fails on an unpinned spelling.
"""

from __future__ import annotations

import re
import sys

AGENT_COMMAND = "npx -y probe-research@latest"

#: How a message sends someone to sign in: nothing happens where this computer already is, and Probe switched off here
#: turns on. Windows has no `sign-in` (the launcher refuses it there). `probe.sdk.session_marker` copies both.
SIGN_IN_COMMAND = "probe login" if sys.platform == "win32" else f"{AGENT_COMMAND} sign-in --if-needed --json"
#: The same where the sign-in itself works and something only a new one makes is missing (a machine id, the MCP's or
#: capture's own key): `--if-needed` would change nothing.
SIGN_IN_AGAIN_COMMAND = "probe login" if sys.platform == "win32" else f"{AGENT_COMMAND} sign-in --json"

#: The link a sign-in answers with is all the person gets: told the command alone, agents handed it over (2 of 2 real
#: chats). Windows' `probe login` opens the browser itself.
_LINK_TAIL = " yourself now; it gives you a link for the person to click"
#: On a switched-off computer: told only how to turn Probe on, agents left the switch to the person and handed over the
#: command (2 of 5 real chats), and one still did when no word said who runs it ("yourself"). Running it only makes the
#: link; the click is the person's yes.
_SWITCH_TAIL = " yourself now and give the person its link; Probe stays off until they click it"


def make_sign_in_hint(command: str) -> str:
    """THE words that tell an agent to sign in with `command`; a fix that is no `sign-in` is only named."""
    return f"run `{command}`{_LINK_TAIL if ' sign-in ' in f' {command} ' else ''}"


#: Every message that sends an agent to sign in ends in one of these. `probe.sdk.session_marker` copies both.
SIGN_IN_HINT = make_sign_in_hint(SIGN_IN_COMMAND)
SIGN_IN_AGAIN_HINT = make_sign_in_hint(SIGN_IN_AGAIN_COMMAND)
TURN_ON_HINT = SIGN_IN_HINT.replace(_LINK_TAIL, _SWITCH_TAIL)

#: One agent's command in a line, with what it sets before itself (`PROBE_BASE_URL=... npx ...`).
_COMMAND_IN_TEXT = re.compile(rf"`([^`]*?){re.escape(AGENT_COMMAND)} ([^`]+)`")
_PERSON_COMMANDS = {"install": "wizard", "sign-in": "login"}
#: What only an agent types: `--json`, the answers it gives ahead, and the flag that says the person asked.
_AGENT_FLAGS = ("--json", "--yes", "--manual", "--directed")


def to_person_commands(text: str) -> str:
    """A line written for an agent, with the command a person types in place of the agent's."""
    def swap(found: re.Match[str]) -> str:
        words = [word for word in found[2].split() if word not in _AGENT_FLAGS]
        return f"`{found[1]}probe {_PERSON_COMMANDS.get(words[0], ' '.join(words))}`" if words else found[0]

    return _COMMAND_IN_TEXT.sub(swap, text.replace(_LINK_TAIL, "").replace(_SWITCH_TAIL, ""))
