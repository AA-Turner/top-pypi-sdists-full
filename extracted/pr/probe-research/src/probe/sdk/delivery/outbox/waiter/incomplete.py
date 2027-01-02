"""DeliveryIncomplete: `finish()` (or `probe run end`) could not confirm a run's writes reached the
server. Raised only for loss or a definite stall, never for slowness; the writes stay on disk."""

from __future__ import annotations

from probe.foundation.agent_command import SIGN_IN_HINT
from probe.sdk import errors
from probe.sdk.delivery.outbox.drain.credentials import render_job_key
from probe.sdk.delivery.outbox.waiter.outcome import REFUSED_OUTCOMES, SET_ASIDE_WHY, WaitOutcome, WaitResult

#: What to do next, per outcome (the message's last sentence).
_NEXT = {
    WaitOutcome.REFUSED: "see `probe outbox status`; fix the cause, then `probe outbox retry`",
    WaitOutcome.SET_ASIDE: (
        "the refused ones stay in the outbox, as dead letters until its cleanup moves them to discarded/, "
        "with nothing to send again (`probe outbox status`)"
    ),
    WaitOutcome.UNSENT: (
        "check each is not in Probe, then `probe outbox retry <op id>` sends it (`probe outbox status` lists them)"
    ),
    WaitOutcome.LOGIN_REFUSED: f"to sign in again, {SIGN_IN_HINT}; the writes go out on their own then",
    WaitOutcome.PAUSED: "`probe outbox resume` sends them",
    WaitOutcome.RETIRED_HERE: "they go out on their own once Probe is on",
    WaitOutcome.STALLED: "they are retried every hour; `probe outbox retry` tries them now",
    WaitOutcome.UNREACHABLE: "the background worker keeps trying for a day; `probe outbox status` shows them",
    WaitOutcome.WORKER_CRASH_LOOP: "see the outbox's drainer.log; `{command}` sends them in the foreground",
    WaitOutcome.NO_SENDER: "`{command}` sends them where a Probe service can run (it starts one)",
    WaitOutcome.KEY_NOT_HANDED: (
        "to send them, run `{key} probe outbox drain` with PROBE_OUTBOX_DIR={outbox}{server} "
        "where a Probe service can run (it starts one), before this container or job exits; where none can, "
        "copy that folder to a machine with Probe first"
    ),
    WaitOutcome.OLD_WORKER: "an older probe-research is sending this outbox; upgrade it or stop it",
    WaitOutcome.NEEDS_NEWER_SERVICE: "{newer_service_advice}; they wait, in order, until then",
    WaitOutcome.CLOSE_UNRECORDED: "free space next to the outbox (`probe outbox status`); the server closes the run when it goes quiet",
    WaitOutcome.DATA_REFUSED: "`probe run get {run}` lists them under `ingest.refusals`",
}

_WHY = {
    WaitOutcome.REFUSED: "the server refused {refused} of them for good",
    WaitOutcome.UNSENT: (
        "{unsent} may already be in Probe (no clear answer came to their send), so they were kept, not sent again, "
        "as a second send could write them twice"
    ),
    WaitOutcome.SET_ASIDE: "the server refuses {set_aside} of them for good (" + SET_ASIDE_WHY + ")",
    WaitOutcome.LOGIN_REFUSED: "the server refused this machine's credential",
    WaitOutcome.PAUSED: "the outbox is paused",
    WaitOutcome.RETIRED_HERE: "{retired_here}",
    WaitOutcome.STALLED: "{held} kept failing and were set aside",
    WaitOutcome.UNREACHABLE: "the server could not be reached for {minutes} minutes",
    WaitOutcome.WORKER_CRASH_LOOP: "the background worker kept dying without delivering",
    WaitOutcome.NO_SENDER: "no Probe service here took them to send",
    WaitOutcome.KEY_NOT_HANDED: "the API key passed in code never reached a Probe service, and nothing else here holds it",
    WaitOutcome.OLD_WORKER: "an older worker ({holder}) holds the outbox and did not step aside",
    WaitOutcome.NEEDS_NEWER_SERVICE: (
        "a write of this run is of a newer outbox format than the Probe service here ({service_version}) reads"
    ),
    WaitOutcome.CLOSE_UNRECORDED: "the close itself could not be sent nor saved to the outbox",
}


class DeliveryIncomplete(errors.RosError):
    """Some of a run's writes did not reach the server. ``result`` says where they stand:
    ``outcome`` (why), ``pending``, ``held``, ``failed``, ``set_aside``. Nothing is lost: they stay on disk."""

    def __init__(self, result: WaitResult, *, minutes: int = 10) -> None:
        self.result = result
        self.outcome = result.outcome
        self.run_ref = result.run_ref
        super().__init__(describe(result, minutes=minutes))


def describe(result: WaitResult, *, minutes: int = 10) -> str:
    """One plain sentence a researcher can act on."""
    from probe.sdk.settings.settings import TOKEN_ENV  # at use: the service loads this module, not the settings

    if result.outcome == WaitOutcome.DATA_REFUSED:
        return _describe_refusals(result)
    left = result.pending + result.held + result.failed + result.set_aside
    why = _WHY.get(result.outcome, str(result.outcome)).format(
        refused=result.failed - result.unsent, unsent=result.unsent, held=result.held, set_aside=result.set_aside, minutes=minutes, holder=result.holder or "?",
        service_version=result.service_version or "unknown version",
        retired_here=(result.retired_here or "Probe is off on this computer").rstrip("."),
    )
    next_step = _NEXT.get(result.outcome, "see `probe outbox status`")
    key = result.key or render_job_key([TOKEN_ENV], whose="that")
    if result.outcome == WaitOutcome.REFUSED and result.unsent:  # the rest kept unsent: say them too
        why = f"{why}, and " + _WHY[WaitOutcome.UNSENT].format(unsent=result.unsent)
        next_step = f"{next_step}; for the ones kept unsent, {_NEXT[WaitOutcome.UNSENT]}"
    if result.no_sender_why and result.outcome in (WaitOutcome.NO_SENDER, WaitOutcome.KEY_NOT_HANDED):
        why = f"{why}: {result.no_sender_why}"  # why none took them (T2b)
    error = f" (first error: {result.first_error[:200]})" if result.first_error else ""
    server = ""
    if result.server:
        server = f" and PROBE_BASE_URL={result.server}" if _is_plain_url(result.server) else _SERVER_NOT_SHOWN_ADVICE
    return (
        f"run {result.run_ref}: {left} write(s) not {'confirmed ' if result.outcome == WaitOutcome.UNSENT else ''}"
        f"delivered: {why}{error}. "
        f"They are kept on disk; "
        f"{next_step.format(outbox=result.outbox or '<the outbox>', server=server, key=key, newer_service_advice=_get_newer_service_advice(), command=result.drain_command or 'probe outbox drain')}."
    )


#: `WaitResult.server` for an address carrying userinfo, a query or a fragment: never printed, and a
#: scrubbed copy would not match the queued writes, so the advice names it without showing it.
_SERVER_NOT_SHOWN = "<not shown>"
_SERVER_NOT_SHOWN_ADVICE = (
    " and PROBE_BASE_URL set to the exact server address the run used (not shown here: it carries credentials)"
)


def get_recovery_server(base_url: str | None) -> str | None:
    """The server a recovery drain must be told (`PROBE_BASE_URL`), exactly as the run had it; None for
    the default one, which a fresh shell's drain matches by itself (both judged by
    `settings.hosted.is_same_service`). An address with userinfo, a query or a fragment is never kept here: it
    is printed, and a URL can carry a secret."""
    from probe.sdk.settings.hosted import is_same_service
    from probe.sdk.settings.settings import DEFAULT_BASE_URL

    if not base_url or is_same_service(base_url, DEFAULT_BASE_URL):
        return None
    server = base_url.strip().rstrip("/")
    return server if _is_plain_url(server) else _SERVER_NOT_SHOWN


def _is_plain_url(url: str) -> bool:
    """Whether ``url`` is an address with nothing secret in it: a scheme and a host, and no userinfo,
    query or fragment."""
    from urllib.parse import urlsplit

    try:
        parts = urlsplit(url)
    except ValueError:
        return False
    return bool(parts.scheme and parts.netloc) and "@" not in parts.netloc and not parts.query and not parts.fragment


def _describe_refusals(result: WaitResult) -> str:
    """Which kinds of refusal the server recorded, in its own words (I15d)."""
    points = sum(int(r.get("points") or 0) for r in result.refusals)
    return (
        f"run {result.run_ref}: the server did not store {points:,} point(s) "
        f"({'; '.join(_get_refusal_texts(result))}). {_NEXT[WaitOutcome.DATA_REFUSED].format(run=result.run_ref)}."
    )


def describe_refusals(error: DeliveryIncomplete) -> str | None:
    """What the server said of the writes it refused, in its own words; None when it refused none."""
    if error.result.refusals:
        return "; ".join(_get_refusal_texts(error.result))
    return (error.result.first_error or "no reason given") if error.outcome in REFUSED_OUTCOMES else None


def _get_refusal_texts(result: WaitResult) -> list[str]:
    """Each kind of refusal's sentence, once."""
    return list(dict.fromkeys((refusal.get("message") or {}).get("text") or str(refusal.get("kind") or "refused")
                              for refusal in result.refusals))


def _get_newer_service_advice() -> str:
    """How to get a Probe service that reads newer writes: the CLI's update where this machine has a
    CLI install; on a pip-only box, the package in the environment that started the older service."""
    try:
        from probe.foundation.service_api import paths
        from probe.foundation.service_api.start import get_cli_python
        from probe.sdk.delivery.sink import run_on_home

        # The CLI's record and interpreter are in the home: one that stopped answering never holds a close's message
        # (cluster smoke S6, `finish()`'s settle); unanswered, the CLI's advice. Keyed by the folder it reads.
        has_cli = run_on_home(lambda: get_cli_python() is not None, True, paths.runtime_path().parent)
    except Exception:  # noqa: BLE001 -- unknown: the CLI's advice
        has_cli = True
    if has_cli:
        return "update Probe on this machine (`probe update`)"
    return "upgrade probe-research in the environment that started the older Probe service (`pip install -U probe-research`)"
