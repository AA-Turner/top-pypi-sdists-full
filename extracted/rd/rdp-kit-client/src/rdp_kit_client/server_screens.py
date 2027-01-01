"""Screens on the server: what a server that makes its own screens does with them for this
connection (the product owner's "Screens on the server", part B; FreeRDP's /screens-on-server).

| Mode | Asked of the server                                                        |
|------|----------------------------------------------------------------------------|
| auto | nothing: its own rules, as before the choice (FreeRDP's own "auto" is the   |
|      | phone's: a session that had a client keeps its screens, also a phone's one) |
| make | this computer's screens; the session's others go, their windows move        |
| keep | nothing is made or removed                                                  |

In every mode the screens belong to the device that made them, until it leaves.

A forced choice (make, keep) is honoured or refused, never dropped quietly: a client whose /help
does not name the option does not connect with it, and what the server did comes as one line of
the client, once per connection when it is known:

    screens on the server: other-device

The words are client_common_screens_answer()'s verdicts, spelled by the SDL client
(client/SDL/SDL3/sdl_screens_answer.hpp, whose test has the same list as tests/
test_server_screens.py). A client without that line tells nothing, and nothing is guessed.

"Screens to show" (the ticks, FreeRDP's /server-screens) has a line of its own, from the same file:

    screens to show: refused

refused: the server can't change what it sends; missing: it has none of the ticked screens; either
one is said once per connection, and shown when only the ticked ones show after all.
"""

import re

AUTO, MAKE, KEEP = "auto", "make", "keep"
MODES = (AUTO, MAKE, KEEP)
LABELS = {AUTO: "Auto", MAKE: "Make new screens", KEEP: "Keep the server's"}
ARG = "/screens-on-server:"  # also what the client's /help names when it knows the option

# beside "Make new screens", before connecting (the product owner's words 1)
MAKE_HELP = ("Extra screens are removed. Their windows move to the screens that stay, and don't "
             "move back.")
# what the server did, by the client's word; "" when it did as asked (words 2 to 6). An answer of
# a newer server has no words yet: the log has the client's line.
SAID = {
    "made": "",
    "kept": "",
    "other-device": "Another device is using these screens, so they were not changed. To make new "
                    "ones, disconnect it and connect again.",
    "real-screens": "This computer shows its real monitors, so new screens can't be made.",
    "view-only": "This connection is view only, so it can't change the screens.",
    "too-old": "This server is too old for this choice and used its own rule. The screens may have "
               "changed.",
    "unknown-server": "This server doesn't know this choice and decides about the screens itself.",
    "unknown-answer": "",
}
# the ticks can't be honoured (the product owner's words)
TICKS_UNUSED = ("This server can't show only the screens you ticked, so all of them are shown. To "
                "look at one, clear the ticks in Screens to show, connect again, and pick the "
                "screen during the session, in the round button's panel.")
TICKS_SHOWN = "shown"
TICKS_WORDS = ("refused", "missing", TICKS_SHOWN)
_TICKS = re.compile(r"(?:^|\]: )screens to show: ([a-z-]+)\s*$")
_LINE = re.compile(r"(?:^|\]: )screens on the server: ([a-z-]+)\s*$")


def of_saved(v: dict) -> str:
    """The mode of a saved connection: Auto for one saved before the choice, or with a mode this
    version does not know."""
    mode = v.get("screens_on_server")
    return mode if mode in MODES else AUTO


def args(mode: str) -> list[str]:
    """What the client gets for a mode: nothing for Auto."""
    return [ARG + mode] if mode in (MAKE, KEEP) else []


def read_line(line: str) -> str | None:
    """The client's word for what the server did, None for any other line."""
    m = _LINE.search(line)
    return m.group(1) if m else None


def read_ticks(line: str) -> str | None:
    """The client's word for the ticks in Screens to show, None for any other line."""
    m = _TICKS.search(line)
    return m.group(1) if m else None
