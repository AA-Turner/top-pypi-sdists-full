"""DiagnosticBundleHandler (OpHandler): a debug log `probe doctor --bundle --send` could not send, sent by the drain:
an upload slot, the zip from `blobs/`, then complete (outbox T9.23). Also the zip's PUT both sends use (`put_zip`)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING, Any

from probe.generated.api_paths import DIAGNOSTICS_BUNDLES
from probe.generated.units import BYTES_PER_MIB

from .... import errors
from ..ops import BUNDLE_UPLOADED_KEY, get_agent_sent_at, get_owed_line
from .....foundation.durable.durable import write_text_atomic

if TYPE_CHECKING:
    from probe.sdk.delivery.journal.journal import Journal

#: The upload-slot route (`app/ops/diagnostics/router.py`). A resend of the same zip answers the open bundle for
#: its sha256, so a lost reply never makes a second one.
ROUTE = DIAGNOSTICS_BUNDLES
#: How long the drain's PUT of the zip may take (the live send's `debug_bundle.UPLOAD_PUT_TIMEOUT_S`).
PUT_TIMEOUT_S = 120.0
#: On the op once the zip is stored: the bundle's id, so a lost complete is asked again, never re-opened.
UPLOADED_KEY = BUNDLE_UPLOADED_KEY
#: A complete answering these after the id was saved (the row swept by retention, the object never seen):
#: the op starts over with a new slot, once (`RESTARTED_KEY`).
RESTART_STATUSES = frozenset({404, 409})
RESTARTED_KEY = "restarted"
#: How long an agent's log waits while the person's answer cannot be read.
UNREADABLE_WAIT_S = 300.0


def deliver_bundle(journal: Journal, client: Any, op_path: Path, op: dict) -> dict:
    """Open (or reopen) the slot, PUT the staged zip, complete it; raises the transport or client error that
    stopped it. The bundle id is saved on the op before complete, so a retry completes that one; a complete
    answering 404 or 409 (the row swept, the object gone) starts over once with a new slot. A 403 about this
    write, not the login, is a dead letter: never a hold on the person's other queued writes."""
    from ....settings.key_refusal import credential_refused
    from ..classify import get_access_refusal

    _check_choice(op)
    try:
        answer = _deliver(journal, client, op_path, op)
    except errors.ScopeError as exc:
        if credential_refused(403, str(exc)):
            raise  # the login itself (revoked, expired, not a member): parked until the next login
        raise get_access_refusal(exc, "queued debug log") from None
    _record_owed_line(op)
    return answer


def _record_owed_line(op: dict) -> None:
    """The log an agent sent landed only now: its chat's next turn end tells the person, or a later session start."""
    owed = get_owed_line(op)
    if not isinstance(owed, dict):
        return
    from probe.sdk import session_marker

    session_marker.record_feedback_sent(str(op["bundle"].get(UPLOADED_KEY)), session_marker.SENT_REPORT,
                                        session=owed.get("session"))


def _check_choice(op: dict) -> None:
    """An agent's log goes only while the person has not said no to product feedback: off drops it, an answer that
    cannot be read keeps it waiting (D6, D7). One a person sent, or asked their agent to send, always goes (D9)."""
    sent_at = get_agent_sent_at(op)
    if sent_at is None:
        return
    from probe.sdk.session_marker import FEEDBACK_REFUSED_OFF, get_feedback_refusal
    from ...outbox.drain.report import OpInProgress, StaffReportRefused

    refusal = get_feedback_refusal(sent_at)
    if refusal == FEEDBACK_REFUSED_OFF:
        raise StaffReportRefused("Share product feedback was turned off on this computer")
    if refusal is not None:
        raise OpInProgress("Probe's settings on this computer can't be read", retry_after=UNREADABLE_WAIT_S)


def _deliver(journal: Journal, client: Any, op_path: Path, op: dict) -> dict:
    bundle = op.get("bundle") if isinstance(op.get("bundle"), dict) else {}
    slot_body = bundle.get("slot")
    source = journal.blob_path(op)
    if not isinstance(slot_body, dict) or source is None:
        raise errors.ValidationError(f"debug log op {op.get('op_id')} names no slot or staged zip", status=422)
    while True:
        bundle_id = bundle.get(UPLOADED_KEY)
        if not isinstance(bundle_id, str) or not bundle_id:
            if not source.exists():
                raise errors.ValidationError(f"the staged debug log for op {op.get('op_id')} is gone ({source})",
                                             status=422)
            created = client.transport.request("POST", ROUTE, json_body=slot_body)
            slot = _read_slot(created)
            _check_choice(op)  # asked again: a No may have been said while the slot was opened
            bundle_id = _put_slot(slot, source)
            _save(op_path, op, bundle, **{UPLOADED_KEY: bundle_id})
        _check_choice(op)  # and once the zip is stored: an open bundle is dropped by the server
        try:
            done = client.transport.request("POST", f"{ROUTE}/{bundle_id}/complete")
        except errors.RosError as exc:
            if exc.status not in RESTART_STATUSES or bundle.get(RESTARTED_KEY) or not source.exists():
                raise
            bundle.pop(UPLOADED_KEY, None)
            _save(op_path, op, bundle, **{RESTARTED_KEY: True})
            continue
        return _read_json(done)


def _save(op_path: Path, op: dict, bundle: dict, **changes: Any) -> None:
    """Write the op's progress down before the next step, so a crash or a retry resumes from it."""
    bundle.update(changes)
    op["bundle"] = bundle
    write_text_atomic(op_path, json.dumps(op, indent=2) + "\n", mode=0o600)


def _read_slot(response: Any) -> tuple[str, dict]:
    """The bundle id and its upload slot from the create's answer; a malformed one is a server fault."""
    parsed = _read_json(response)
    bundle_id, slot = parsed.get("id"), parsed.get("upload")
    if not isinstance(bundle_id, str) or not bundle_id or not isinstance(slot, dict):
        raise errors.ServerError("the debug log's upload slot came back malformed", status=502)
    return bundle_id, slot


def put_zip(slot: dict, path: Path, *, timeout: float = PUT_TIMEOUT_S) -> Any:
    """Send the zip with exactly the slot's method, URL and headers (no credential of ours: the slot carries its
    own capability), streamed with its length declared; the httpx response. Raises `TransportError` when no
    connection was made, `ValidationError` for a slot with no URL or a zip that cannot be read."""
    import httpx

    method = str(slot.get("method") or "PUT").upper()
    url = slot.get("url")
    headers = {str(k): str(v) for k, v in (slot.get("headers") or {}).items() if str(k).lower() != "content-length"}
    if not isinstance(url, str) or not url:
        raise errors.ValidationError("the debug log's upload slot names no URL", status=422)
    try:
        # A chunked PUT is refused: the zip's exact size, also the `bytes` the slot was asked for.
        headers["Content-Length"] = str(path.stat().st_size)
        handle = open(path, "rb")  # noqa: SIM115 -- closed below
    except OSError as exc:
        raise errors.ValidationError(f"the debug log cannot be read ({type(exc).__name__})", status=422) from None
    try:
        from .....foundation.tls.tls import ssl_context

        with handle, httpx.Client(timeout=httpx.Timeout(timeout, connect=5.0), verify=ssl_context(),
                                  follow_redirects=False) as http:
            return http.request(method, url, content=iter(lambda: handle.read(BYTES_PER_MIB), b""), headers=headers)
    except Exception as exc:  # noqa: BLE001 -- no connection (DNS, TLS setup, a dropped link)
        raise errors.TransportError(f"the debug log's upload did not reach storage ({type(exc).__name__})") from None


def _put_slot(created: tuple[str, dict], source: Path) -> str:
    """PUT the zip into the slot; returns the bundle id. A refusal the same bytes would meet again is permanent;
    an expired slot (401), 408, 429 or 5xx is tried again with a new slot."""
    bundle_id, slot = created
    status = put_zip(slot, source).status_code
    if status < 400:
        return bundle_id
    if status in (413, 422):
        raise errors.ValidationError(f"storage refused the debug log ({status})", status=status)
    if status == 403:
        raise errors.UploadRefused(f"storage refused the debug log's slot ({status})", status=status)
    raise errors.ServerError(f"storage answered {status} to the debug log", status=status)


def _read_json(response: Any) -> dict:
    try:
        parsed = response.json()
    except ValueError:
        return {}
    return parsed if isinstance(parsed, dict) else {}
