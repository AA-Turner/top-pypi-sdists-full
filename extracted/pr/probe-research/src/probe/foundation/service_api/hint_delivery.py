"""Whether the hints the Probe service posts reach a session's agent (the `delivery_receipt` state), and why a
session gets none.
Stdlib only: the service's start path, the mailbox reader and `probe status` read it."""

from __future__ import annotations

import enum


class DeliveryState:
    """Whether the hints posted to a session reach its agent (`delivery_receipt`)."""

    OK = "ok"  # a deliverer is there (its heartbeat), or a hint was shown lately
    UNPROVEN = "unproven"  # neither yet: the session's reader keeps its prompt turns and check-ins
    UNDELIVERABLE = "undeliverable"  # hints posted here keep missing chances to be shown


class HintsOff(str, enum.Enum):  # noqa: UP042 -- not compat's StrEnum: the service's start path is stdlib only
    """Why the Probe service asks for no hints for a session (`off` in its `.delivery` file, for `probe doctor`)."""

    NO_KEY = "no_key"  # no usable Probe key: none in its shell, none in its CLI config
    #: Its shell's PROBE_BASE_URL is not where the CLI config's key was signed in, and it names no key of its own.
    OTHER_ADDRESS = "other_address"
    KEY_REFUSED = "key_refused"  # the server answered 401 / 403: not asked again for a while
