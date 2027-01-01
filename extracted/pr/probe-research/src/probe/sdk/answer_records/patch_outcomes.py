"""What became of what a joining script says of its run (`probe.init(name=, description=, intent=)`) and of a config
update, once queued: whoever delivers the write records what the run did not take, and the process that queued it says
so (its poll), or `probe sync` does. None of it is a lost write: the run has its own words, or a newer attempt's."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

from ...foundation.compat.compat import StrEnum
from ...foundation.durable.durable import AppendLockBusy
from ...foundation.safe_warn import safe_warn
from ...generated.run_text_outcome import RunTextOutcome
from .. import errors, routes
from ..missing_text import TextStands
from .answer_records import load_records, update_records
from .patch_features import CONFIG_MERGE, TEXT_IF_ABSENT, PatchFeature, find_untaken

if TYPE_CHECKING:
    from ..client.client import Client

#: The journal file, one entry per op id.
PATCH_OUTCOMES_FILE = "patch_outcomes.json"
#: The newest this many entries stay: a queue folder outlives its runs.
_RECORDED_MAX = 1000
#: The server's 409 codes for a run whose name stands.
_NAME_STANDS = frozenset({TextStands.NAME_KEPT, TextStands.NAME_CHANGED})
#: All a script's offer may hold: the server refuses a PATCH whole, so with anything else a refusal loses that.
_OFFER_FIELDS = frozenset({TEXT_IF_ABSENT.field, "name", "expected_name", "script_name", "authored_by", "write_epoch"})


class PatchFate(StrEnum):
    #: The run says something else, which stays.
    KEPT = "kept"
    #: The server is too old to read the field.
    UNTAKEN = "untaken"
    #: A newer attempt of the run took it over, and says its own.
    SUPERSEDED = "superseded"


@dataclass(frozen=True, slots=True)
class PatchOutcome:
    """``names``: `name`, `description`, `intent`, or the keys of a config update (``is_config``)."""

    run: str
    fate: PatchFate
    names: tuple[str, ...]
    #: The script's name for the run, when that is what it kept its own over.
    script_name: str | None = None
    is_config: bool = False
    #: As queued: the run may have been a `local:` one then.
    run_ref: str | None = field(default=None, compare=False)

    def describe(self) -> str:
        if self.is_config:
            return (f"this Probe server cannot merge a run's config after it started (feature {CONFIG_MERGE.name}), so "
                    f"{sorted(self.names)} were not recorded. Pass config= when the run is created, or upgrade the "
                    "server.")
        if self.script_name is not None:
            return (f"run {self.run} was renamed since it was read, its name was chosen and is kept, or an earlier "
                    f"attempt already ran; it keeps that name, not {self.script_name!r}")
        what = " and ".join(self.names)
        if self.fate is PatchFate.SUPERSEDED:
            given = ", ".join(f"{name}=" for name in self.names)
            return f"a newer attempt of run {self.run} took it over, so this attempt's probe.init({given}) is not used"
        flags = " ".join(f"--{name} 'TEXT'" for name in self.names)
        why = (f"run {self.run} already has another {what}, so the script's is not used" if self.fate is PatchFate.KEPT
               else f"this Probe server is too old to add the script's {what} to run {self.run}")
        return f"{why}. Set it at launch: probe exec --name 'TITLE' {flags} -- CMD"


def is_script_offer(op: dict) -> bool:
    """Whether ``op`` only says what a joining script calls its run: the run's own words win over it, so nothing waits
    for it and a refusal that says they did loses nothing."""
    body = op.get("body")
    return (isinstance(body, dict) and bool(body.get(TEXT_IF_ABSENT.field) or body.get("script_name"))
            and _OFFER_FIELDS.issuperset(body))


def find_declined_offer(op: dict, exc: BaseException) -> PatchOutcome | None:
    """What a refused ``op`` offered a run that has its own words, or a newer attempt; None for any other refusal."""
    if not is_script_offer(op):
        return None
    body, run = op["body"], _get_run(op)
    is_stale = errors.names_stale_write_epoch(exc)
    if body.get("script_name"):
        code = exc.detail.get("code") if isinstance(getattr(exc, "detail", None), dict) else None
        if is_stale or code in _NAME_STANDS:
            return PatchOutcome(run, PatchFate.KEPT, ("name",), script_name=str(body.get("name")))
        return None
    return PatchOutcome(run, PatchFate.SUPERSEDED, tuple(body[TEXT_IF_ABSENT.field])) if is_stale else None


def record_answer(client: "Client", journal_dir: Path, op: dict, answer: object) -> None:
    """A drain's send: keep what ``answer`` says the run did not take of ``op``, on ``client`` when the record file is
    held by another process. Never raises: ``op`` has landed."""
    try:
        outcomes = _read_outcomes(client, op, answer)
        if not record_outcomes(journal_dir, op, outcomes):
            client.__dict__.setdefault("_unrecorded_outcomes", []).extend(outcomes)
    except Exception:  # noqa: BLE001 -- see the docstring
        return


def _read_outcomes(client: "Client", op: dict, answer: object) -> list[PatchOutcome]:
    body = op.get("body")
    if op.get("method") != "PATCH" or not isinstance(body, dict):
        return []
    try:
        untaken = find_untaken(client, [body], answer=answer)
    except errors.RosError:  # it cannot be asked now: nobody can say the field was dropped
        untaken = {}
    run, offered = _get_run(op), body.get(TEXT_IF_ABSENT.field) or {}
    if TEXT_IF_ABSENT in untaken:
        return [PatchOutcome(run, PatchFate.UNTAKEN, tuple(offered))]
    if CONFIG_MERGE in untaken:
        return [PatchOutcome(run, PatchFate.UNTAKEN, tuple(body[CONFIG_MERGE.field]), is_config=True)]
    outcomes = (answer.get(TEXT_IF_ABSENT.answer_field) if isinstance(answer, dict) else None) or {}
    kept = tuple(name for name in offered if outcomes.get(name) == RunTextOutcome.KEPT)
    return [PatchOutcome(run, PatchFate.KEPT, kept)] if kept else []


def record_outcomes(journal_dir: Path, op: dict, outcomes: Iterable[PatchOutcome]) -> bool:
    """For the process that queued ``op``, or the `probe sync` under way. False: not recorded. Never raises."""
    entries = {f"{op.get('op_id')}\t{one.fate}": {
        "producer": op.get("producer_id"), "run_ref": op.get("run_ref"), "run": one.run, "fate": one.fate.value,
        "names": list(one.names), "script_name": one.script_name, "is_config": one.is_config,
    } for one in outcomes}  # fmt: skip
    if not entries:
        return True

    def add(recorded: dict[str, dict]) -> None:
        recorded.update(entries)
        for key in list(recorded)[:-_RECORDED_MAX]:
            del recorded[key]

    try:
        update_records(Path(journal_dir) / PATCH_OUTCOMES_FILE, add)
    except Exception:  # noqa: BLE001 -- a notice about a write never breaks its delivery
        return False
    return True


def take_outcomes(client: "Client", journal_dir: Path) -> list[PatchOutcome]:
    """`probe sync`'s read: what is recorded, which goes with it, and what its own ``client`` could not record. What it
    cannot lock is said all the same, and stays."""
    return [*client.__dict__.pop("_unrecorded_outcomes", []), *_take_recorded(Path(journal_dir) / PATCH_OUTCOMES_FILE)]


def _take_recorded(file: Path) -> list[PatchOutcome]:
    recorded_now = load_records(file)
    if not recorded_now:
        return []
    taken: list[PatchOutcome] = []

    def take(recorded: dict[str, dict]) -> None:
        taken.extend(_to_outcome(entry) for entry in recorded.values())
        recorded.clear()

    try:
        update_records(file, take)
    except AppendLockBusy:
        return [_to_outcome(entry) for entry in recorded_now.values()]
    return taken


def count_untaken(outcomes: Iterable[PatchOutcome], *, asked: dict[PatchFeature, int]) -> dict[PatchFeature, int]:
    """What a `probe sync` delivered to a server that dropped it, each loss once. ``asked``: how many its server said,
    before the delivery, it would not take. A rolling deploy may answer that from one version and take the write on
    another, so where a write's own answer tells, only what was recorded then counts."""
    fields = [CONFIG_MERGE if one.is_config else TEXT_IF_ABSENT for one in outcomes if one.fate is PatchFate.UNTAKEN]
    counts = {feature: fields.count(feature) for feature in (CONFIG_MERGE, TEXT_IF_ABSENT)}
    for feature, count in asked.items():
        if feature.answer_field is None:
            counts[feature] = max(counts[feature], count)
    return {feature: count for feature, count in counts.items() if count}


def warn_recorded_outcomes(client: "Client") -> None:
    """The queueing process's poll: what was recorded for its own writes, never another rank's of the same run."""
    journal: Any = client.journal
    producer = getattr(journal, "_producer_id", None)
    for entry in load_records(Path(journal.dir) / PATCH_OUTCOMES_FILE).values():
        if entry.get("producer") == producer and entry.get("run_ref") in client._my_runs:
            warn_outcome(client, _to_outcome(entry))


def warn_outcome(client: "Client", outcome: PatchOutcome) -> None:
    """Said once per run and word in the life of ``client``, whoever found out first."""
    said: set = client.__dict__.setdefault("_said_outcomes", set())
    ref = outcome.run_ref or outcome.run
    names = tuple(name for name in outcome.names if (ref, outcome.is_config, name) not in said)
    if not names:
        return
    said.update((ref, outcome.is_config, name) for name in names)
    told = PatchOutcome(outcome.run, outcome.fate, names, outcome.script_name, outcome.is_config)
    safe_warn.warn(f"probe: {told.describe()}", stacklevel=safe_warn.get_user_stacklevel())


def _to_outcome(entry: dict) -> PatchOutcome:
    return PatchOutcome(str(entry.get("run")), PatchFate(entry.get("fate")), tuple(entry.get("names") or ()),
                        entry.get("script_name"), bool(entry.get("is_config")), entry.get("run_ref"))


def _get_run(op: dict) -> str:
    return str(routes.run_ref_of(str(op.get("path") or "")) or op.get("run_ref") or "RUN")
