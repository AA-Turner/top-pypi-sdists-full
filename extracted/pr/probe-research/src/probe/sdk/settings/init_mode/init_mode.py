"""What probe.init() does and how long it waits (plan 2.5).

Env vars:
  PROBE_MODE          what probe.init() does: `online` (default), `disabled` (a
                      no-op run, no network, no files; see sdk/run/disabled.py) or
                      `offline` (record with no network, `probe sync` later;
                      see sdk/delivery/offline/offline.py)
  PROBE_INIT_FALLBACK `offline`: when an online probe.init() runs out of its
                      budget, record offline (`probe sync`) instead of opening
                      the run deferred in the outbox (T9.8)
  PROBE_INIT_TIMEOUT_SEC  how long probe.init() retries an unreachable or failing
                      API before it opens the run deferred, created by the outbox
                      once Probe answers (default 90; 0 = a few quick retries only)
"""

from __future__ import annotations

import os

from probe.foundation.compat.compat import StrEnum

from ..read_only_seat import get_seat_mode

MODE_ENV = "PROBE_MODE"
INIT_TIMEOUT_ENV = "PROBE_INIT_TIMEOUT_SEC"
DEFAULT_INIT_TIMEOUT_SEC = 90.0


class Mode(StrEnum):
    """What ``probe.init()`` does. W&B's ``WANDB_MODE`` vocabulary."""

    #: Talk to the API (the default).
    ONLINE = "online"
    #: Return a run that does nothing: no client, no network, no outbox.
    DISABLED = "disabled"
    #: Train with no API and deliver later with `probe sync` (plan 2.12).
    OFFLINE = "offline"


def resolve_mode(explicit: str | None = None, *, token: str | None = None) -> Mode:
    """``probe.init(mode=)``, else ``PROBE_MODE``, else online; disabled under a read-only seat (`get_seat_mode`).
    ``token``: the caller's own key, when it is not the one this process finds.

    An unknown value RAISES, not falls back to online: ``PROBE_MODE=disable`` must not quietly go online."""
    raw = explicit if explicit is not None else os.environ.get(MODE_ENV, "")
    value = str(raw).strip().lower() or Mode.ONLINE.value
    try:
        mode = Mode(value)
    except ValueError:
        from ...errors import ValidationError

        choices = ", ".join(mode.value for mode in Mode)
        raise ValidationError(f"{MODE_ENV}={raw!r} is not a mode; use one of: {choices}") from None
    return get_seat_mode(mode, token)


def init_timeout_seconds() -> float:
    """``PROBE_INIT_TIMEOUT_SEC`` (default 90). 0 keeps the old quick-fail behaviour;
    an unreadable value warns and keeps the default."""
    raw = os.environ.get(INIT_TIMEOUT_ENV, "").strip()
    if not raw:
        return DEFAULT_INIT_TIMEOUT_SEC
    try:
        return max(0.0, float(raw))
    except ValueError:
        from ....foundation.safe_warn import safe_warn

        safe_warn.warn(
            f"{INIT_TIMEOUT_ENV}={raw!r} is not a number of seconds; "
            f"using {DEFAULT_INIT_TIMEOUT_SEC:g}"
        )
        return DEFAULT_INIT_TIMEOUT_SEC
