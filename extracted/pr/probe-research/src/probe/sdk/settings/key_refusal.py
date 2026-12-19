"""When Probe refused a CREDENTIAL, as opposed to one request (daemon v2).

Stdlib only and tiny: the CLI prints `KEY_REFUSED_LINE`, the daemon's tools read it and
`probe.daemon.session.probe_api` applies the same rule, with no imports between them (the CLI
module takes ~0.6s to load).

Rule: a 401 is always the credential. A 403 is the credential only when its message says
so (team or membership gone, revoked, expired); a missing SCOPE or role, or one
workspace's lock, is an ordinary refusal and the key still works.
"""

from __future__ import annotations

import re

#: Printed under `error: ...` when the daemon ran the command (`PROBE_DAEMON_SESSION`
#: set) and Probe refused the credential. The daemon reads this exact line as "my key
#: was refused", stops and hands the session back.
KEY_REFUSED_LINE = "error: Probe refused this credential (key refused)"

#: The server's 403s that are about the credential, not the request
#: (`app/auth/dependencies.py`, `app/auth/onboarding.py`, the upload guard).
_CREDENTIAL_403 = re.compile(
    r"no active team|active team is required|not a member|team no longer exists|revoked|expired",
    re.IGNORECASE,
)


def credential_refused(status: int | None, message: str | None) -> bool:
    """Did Probe refuse the credential itself (not one request's scope)?"""
    if status == 401:
        return True
    return status == 403 and bool(_CREDENTIAL_403.search(message or ""))


def record_ended_login(token: str | None, base_url: str, message: object) -> None:
    """A 401 that says the key ended for good (`get_ended_credential`), for the key this machine is
    signed in with, sent to the server it signed in to (`token` is the bearer the request carried): write
    the retired mark, so the service stops and stays down until a new sign-in (alerting audit T6). Any
    other key (a job's own, a run token, an ingest or daemon key) or server retires nothing. Never raises."""
    try:
        from ...foundation.server_messages import get_ended_credential

        reason = get_ended_credential(message)  # type: ignore[arg-type]
        if not reason or not token or not _is_login(token, base_url):
            return
        from ...foundation.retired_mark import save_retired_mark

        save_retired_mark(token, reason, base_url)
    except Exception:  # noqa: BLE001 -- the refusal is answered whatever happens here
        pass


def record_accepted_login(token: str | None, base_url: str) -> None:
    """The server took `token` (an authenticated answer): a retired mark naming it ends, as its refusal did
    (an expired SDK key extended, a member added back). Never raises."""
    try:
        from ...foundation.retired_mark import clear_retired_mark, get_fingerprint, load_retired_mark

        mark = load_retired_mark()
        if mark is None or not token or not _is_login(token, base_url):
            return
        fingerprint = get_fingerprint(token)
        if mark.fingerprint == fingerprint:
            clear_retired_mark(fingerprint)
    except Exception:  # noqa: BLE001 -- the mark stays; the next look tries again
        pass


def is_login_retired(*, should_clear_stale: bool = False) -> bool:
    """Is there a retired mark for the key this machine is signed in with now? A mark for another key is a
    sign-in that came after it (an older CLI's, written past `save_context`): not retired, and with
    `should_clear_stale` (the machine's own service only: a job's `PROBE_CONFIG_PATH` may name another key) the
    mark goes. Signed out, the mark stands (only a sign-in clears it). Probe uninstalled here (F1 N-D7): retired
    whatever key the context names."""
    from ...foundation.retired_mark import clear_retired_mark, get_fingerprint, load_retired_mark
    from .settings import load_context

    mark = load_retired_mark()
    if mark is None:
        return False
    if mark.is_uninstalled_here:
        return True
    token = load_context().get("token")
    if token and get_fingerprint(str(token)) != mark.fingerprint:
        if should_clear_stale:
            clear_retired_mark(mark.fingerprint)
        return False
    return True


def _is_login(token: str, base_url: str) -> bool:
    """Is `token` the current context's key, used at that context's server (`base_url`'s origin)?"""
    from .hosted import is_same_service
    from .settings import DEFAULT_BASE_URL, load_context

    context = load_context()
    if context.get("token") != token:
        return False
    return is_same_service(_get_origin(base_url), _get_origin(context.get("base_url") or DEFAULT_BASE_URL))


def _get_origin(url: object) -> str:
    from urllib.parse import urlsplit

    try:
        parts = urlsplit(str(url or ""))
    except ValueError:
        return ""
    return f"{parts.scheme}://{parts.netloc}".lower() if parts.scheme and parts.netloc else ""
