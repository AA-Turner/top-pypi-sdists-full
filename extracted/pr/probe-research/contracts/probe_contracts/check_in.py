"""The Probe service's check-in: how it asks for its chats' messages, how long a silent chat still counts as listening,
and how long a message waits for its chat.

One request per machine (`POST /v1/sessions/check-in`) for all its chats; a live notice says when to ask sooner.
Standard library only; the service gets the same file (codegen), without the live models' memory."""

from __future__ import annotations

from .units import SECONDS_PER_DAY, SECONDS_PER_HOUR, SECONDS_PER_MINUTE

#: The check-in's path, under the server's address.
CHECK_IN_PATH = "/v1/sessions/check-in"
#: Every chat checks in this often, whatever the live stream said: it is the sign that it still listens.
CHECK_IN_SECONDS = SECONDS_PER_MINUTE
#: ... and this often while an unshown copy is held, or while no live route works.
FAST_CHECK_IN_SECONDS = 30
#: A chat whose last check-in is older than this is not listening; a message's lease lasts as long. Two check-ins and a
#: margin: a network that drops right before one is due still has 90 s to come back.
LISTENING_SECONDS = 2 * CHECK_IN_SECONDS + 30
#: The most chats one check-in names.
MAX_CHATS_PER_CHECK_IN = 50
#: The most messages it says of one chat that this machine holds an unshown copy of; a chat's own poll too.
MAX_HELD = 200
#: The notices the service follows (`LiveEventKind.SESSION_INBOX`, `RUN_ALERT`), its stream's `kinds=`.
FOLLOWED_KINDS = ("session.inbox", "run.alert")
#: Who asks. A check-in, an ack and a goodbye name the machine: its leases are its own. The live stream and the long poll
#: name the Probe service process: a newer stream of one name ends the older, and two services of one machine (two state
#: folders, two containers of one image) would end each other's for ever.
MACHINE_HEADER = "X-Probe-Daemon-Instance"
#: The most Probe service processes one credential may hold a stream from, each in a slot of its own.
MAX_MACHINE_STREAMS_PER_PRINCIPAL = 100
#: How long a message waits for its chat, from when it was written; the machine's own copy waits as long.
MESSAGE_WAIT_SECONDS = 12 * SECONDS_PER_HOUR
#: ... and one that waited while its chat was off but still open (`Message.kept_while_off`).
KEPT_MESSAGE_WAIT_SECONDS = 7 * SECONDS_PER_DAY
#: The most thread comments kept for one chat while it is off; the last one says that some may be missing.
MAX_KEPT_THREAD_COMMENTS = 10
