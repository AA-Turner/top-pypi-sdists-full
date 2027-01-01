"""`probe.init(description=, intent=)` in a run its launcher opened: global rank 0 offers them, the server fills the ones
the run lacks, and one warning names those it keeps another text for (DESIGN.md)."""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING, Any

from ...foundation.safe_warn import safe_warn  # never raises, even under `-W error`
from ...generated.run_text_outcome import RunTextOutcome
from .. import errors
from ..answer_records.patch_features import TEXT_IF_ABSENT
from ..answer_records.patch_outcomes import PatchFate, PatchOutcome, warn_outcome
from ..client.authorship import _put_authorship
from ..routes import WriteOp, path_for

if TYPE_CHECKING:
    from ..client.client import Client
    from ..run.run import Run

#: The `probe.init()` keywords this covers, each also a `probe exec --<name>`.
TEXT_KWARGS = ("description", "intent")


def read_script_text(kw: dict) -> dict[str, str]:
    """What the script says in ``kw``; a blank one says nothing."""
    text = {name: str(kw[name]).strip() for name in TEXT_KWARGS if kw.get(name) is not None}
    return {name: value for name, value in text.items() if value}


def offer_script_text(client: "Client", run: "Run", text: dict[str, str], *, name: str | None,
                      authored_by: str | None) -> None:
    """Online. ``name``: the script's, which decides who wrote the description, as at a create. Probe not answering
    leaves the offer in the outbox, still decided by the server when it lands. Never raises."""
    try:
        if not _is_taken(client):
            _say(client, run, PatchFate.UNTAKEN, _list_unsaid(run, text))
            return
        row = client.write("PATCH", path_for(WriteOp.RUN_PATCH, str(run.id)), _make_offer(run, text, name, authored_by),
                           sync=True, raise_permanent=True, blocking=False)
    except errors.RosError as exc:
        if errors.names_stale_write_epoch(exc):
            _say(client, run, PatchFate.SUPERSEDED, text)
        else:
            _warn_not_added(run, text, exc)
        return
    except Exception as exc:  # noqa: BLE001 -- words about a run never cost the job
        _warn_not_added(run, text, exc)
        return
    if not isinstance(row, dict):  # it waits in the outbox
        _say(client, run, PatchFate.KEPT, _list_others(run, text))
        return
    run._data = {**run._data, **{key: row[key] for key in ("description", "metadata") if key in row}}
    outcomes = row.get(TEXT_IF_ABSENT.answer_field)
    if outcomes is None:  # it could not be asked first, and dropped the offer
        _say(client, run, PatchFate.UNTAKEN, _list_unsaid(run, text))
        return
    _say(client, run, PatchFate.KEPT, [field for field in text if outcomes.get(field) == RunTextOutcome.KEPT])


def queue_script_text(run: "Run", ref: str, text: dict[str, str], *, name: str | None, authored_by: str | None) -> None:
    """Offline: what the launcher typed is on this machine, so another text is named now when it is one the run keeps.
    The rest is queued behind the run's create, for the server to decide when it lands; until then ``run.data`` says what
    the run does, not what is offered."""
    others = _list_others(run, text)
    _say(run._client, run, PatchFate.KEPT, others)
    offered = {field: text[field] for field in _list_unsaid(run, text) if field not in others}
    if offered:
        run._client.write("PATCH", path_for(WriteOp.RUN_PATCH, ref), _make_offer(run, offered, name, authored_by),
                          blocking=False)


def read_run_text(row: dict) -> dict[str, str]:
    """What a run's ``row`` already says, without its blanks."""
    return read_script_text({"description": row.get("description"), "intent": (row.get("metadata") or {}).get("intent")})


def _make_offer(run: "Run", text: dict[str, str], name: str | None, authored_by: str | None) -> dict[str, Any]:
    body: dict[str, Any] = {"text_if_absent": text}
    if (epoch := getattr(run, "write_epoch", None)) is not None:
        body["write_epoch"] = int(epoch)  # an older attempt's offer never fills a newer one
    _put_authorship(body, authored_by, is_new_run_name=bool(name))
    return body


def _is_taken(client: "Client") -> bool:
    try:
        return client.supports_feature(TEXT_IF_ABSENT.name)
    except Exception:  # noqa: BLE001 -- cannot ask: offered anyway; an older server drops it, and its answer says so
        return True


def _list_unsaid(run: "Run", text: dict[str, str]) -> list[str]:
    """The fields of ``text`` the run does not say already."""
    stored = read_run_text(run.data)
    return [field for field, value in text.items() if not _is_same(stored.get(field), value)]


def _list_others(run: "Run", text: dict[str, str]) -> list[str]:
    """The fields of ``text`` the run says something else for, and keeps: any intent, and a description somebody wrote.
    One that may be Probe's own is left to the server's answer."""
    kept = {"intent"} | ({"description"} if run._is_description_kept or run.data.get("description_customized") else set())
    return [field for field in _list_unsaid(run, text) if field in kept and field in read_run_text(run.data)]


def _is_same(stored: str | None, text: str) -> bool:
    """As the server compares them: by their words, whatever the whitespace."""
    return stored is not None and stored.split() == text.split()


def _say(client: "Client", run: "Run", fate: PatchFate, fields: Iterable[str]) -> None:
    warn_outcome(client, PatchOutcome(str(run.id), fate, tuple(fields)))


def _warn_not_added(run: "Run", text: dict[str, str], exc: Exception) -> None:
    flags = " ".join(f"--{field} 'TEXT'" for field in text)
    safe_warn.warn(f"probe: could not add the script's {' and '.join(text)} to run {run.id} ({type(exc).__name__}). Set it "
                   f"at launch: probe exec --name 'TITLE' {flags} -- CMD", stacklevel=safe_warn.get_user_stacklevel())
