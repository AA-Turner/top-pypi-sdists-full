"""When Probe refused a CREDENTIAL, as opposed to one request (daemon v2).

Stdlib only and tiny: the CLI prints `KEY_REFUSED_LINE`, the daemon's tools read it and
`probe.daemon.session.probe_api` applies the same rule, with no imports between them (the CLI
module takes ~0.6s to load).

The rule itself is `foundation/credential_refusal`.
"""

from __future__ import annotations

from ...foundation.credential_refusal import is_credential_refused as credential_refused

#: Printed under `error: ...` when the daemon ran the command (`PROBE_DAEMON_SESSION`
#: set) and Probe refused the credential. The daemon reads this exact line as "my key
#: was refused", stops and hands the session back.
KEY_REFUSED_LINE = "error: Probe refused this credential (key refused)"


def record_ended_login(token: str | None, base_url: str, message: object) -> None:
    """A 401 that says the key ended for good (`get_ended_credential`), for the key this machine is
    signed in with, sent to the server it signed in to (`token` is the bearer the request carried): write
    the retired mark, so the service stops and stays down until a new sign-in (alerting audit T6). Any
    other key (a job's own, a run token, an ingest or daemon key) or server retires nothing. Never raises."""
    try:
        from ...foundation.server_messages import get_ended_credential

        reason = get_ended_credential(message)  # type: ignore[arg-type]
        if not reason or not token or not is_login(token, base_url):
            return
        from ...foundation.retired_mark import save_retired_mark

        save_retired_mark(token, reason, base_url)
    except Exception:  # noqa: BLE001 -- the refusal is answered whatever happens here
        pass


def get_sign_in_again_line(token: str | None, base_url: str) -> str | None:
    """What signs this computer in again after Probe refused ``token``; None when that is not its own login (a sign-in
    renews no job's key). Never raises."""
    from ...foundation.agent_command import SIGN_IN_HINT
    from ...foundation.retired_mark import get_off_here_notice

    try:
        if not token or not is_login(token, base_url):
            return None
    except Exception:  # noqa: BLE001 -- a hint; the refusal itself is already said
        return None
    return get_off_here_notice() or f"To sign in again, {SIGN_IN_HINT}."


def record_accepted_login(token: str | None, base_url: str) -> None:
    """The server took `token` (an authenticated answer): a retired mark naming it ends, as its refusal did
    (an expired SDK key extended, a member added back). Never raises."""
    try:
        from ...foundation.retired_mark import clear_retired_mark, get_fingerprint, load_retired_mark

        mark = load_retired_mark()
        if mark is None or not token or not is_login(token, base_url):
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


def is_login(token: str, base_url: str) -> bool:
    """Is `token` the current context's key, used at that context's server (`base_url`'s origin)?"""
    from .hosted import is_same_service
    from .key_home import get_saved_server
    from .settings import load_context

    context = load_context()
    if context.get("token") != token:
        return False
    return is_same_service(_get_origin(base_url), _get_origin(get_saved_server(context)))


def _get_origin(url: object) -> str:
    from urllib.parse import urlsplit

    try:
        parts = urlsplit(str(url or ""))
    except ValueError:
        return ""
    return f"{parts.scheme}://{parts.netloc}".lower() if parts.scheme and parts.netloc else ""
