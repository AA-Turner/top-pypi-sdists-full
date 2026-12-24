"""What a drain, often in another process, learned about keys: kept in the journal for the job that wrote the text (its
poll, `notices.warn_recorded_hidden`) and for the next `probe` command (`notices.take_recorded_lines`)."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from ...foundation.compat.compat import StrEnum
from ...foundation.keep_secrets import NoticeField
from ..answer_records import load_records, update_records

#: The journal file ("run<TAB>path" -> run, path, rules, line; "run<TAB>" -> run, can_keep).
HIDDEN_SECRETS_FILE = "hidden_secrets.json"
_MAX_RECORDS = 1000
#: Who a command has told (`Reader` values). A run's entry stays for its job's poll; one naming no run goes once the
#: person was told.
_TOLD = "told"


class Reader(StrEnum):
    """Who reads a command's output: a person at a terminal, or an agent. An agent's read never uses up the person's."""

    PERSON = "person"
    AGENT = "agent"


@dataclass(frozen=True)
class RecordedNotice:
    """One entry. ``field``: what was hidden, or None: a write asked to keep its text and the server did not
    (``can_keep`` False: it does not know how; None: it did not answer)."""

    run: str
    field: NoticeField | None = None
    can_keep: bool | None = None


def record_hidden(journal_dir: Path, run: str, fields: Iterable[NoticeField]) -> None:
    _record(journal_dir, {f"{run}\t{item.path}": {"run": run, "path": item.path, "rules": list(item.rules),
                                                  "line": item.line} for item in fields})


def record_unkept(journal_dir: Path, run: str, can_keep: bool | None) -> None:
    _record(journal_dir, {f"{run}\t": {"run": run, "can_keep": can_keep}})


def load_recorded(journal_dir: Path, runs: set[str]) -> list[RecordedNotice]:
    """What is recorded for ``runs``, oldest first."""
    return [_to_notice(entry) for entry in load_records(Path(journal_dir) / HIDDEN_SECRETS_FILE).values()
            if entry.get("run") in runs]


def load_unsaid(journal_dir: Path) -> list[RecordedNotice]:
    """What no command has told the person yet, left as it is."""
    return [_to_notice(entry) for entry in load_records(Path(journal_dir) / HIDDEN_SECRETS_FILE).values()
            if Reader.PERSON.value not in _get_told(entry)]


def take_recorded(journal_dir: Path, reader: Reader) -> list[RecordedNotice]:
    """What no command has told ``reader`` yet, now marked. One open of a file that is not there when nothing was
    hidden."""
    file = Path(journal_dir) / HIDDEN_SECRETS_FILE
    if all(_is_told(entry, reader) for entry in load_records(file).values()):
        return []
    taken: list[RecordedNotice] = []

    def take(recorded: dict[str, dict]) -> None:
        for key, entry in list(recorded.items()):
            if _is_told(entry, reader):
                continue
            taken.append(_to_notice(entry))
            if entry.get("run") or reader is Reader.AGENT:
                entry[_TOLD] = [*_get_told(entry), reader.value]
            else:
                del recorded[key]

    update_records(file, take)
    return taken


def _get_told(entry: dict) -> list[str]:
    told = entry.get(_TOLD)
    return told if isinstance(told, list) else []


def _is_told(entry: dict, reader: Reader) -> bool:
    """The person's own terminal said it: their agent need not hear it again."""
    return bool({reader.value, Reader.PERSON.value} & set(_get_told(entry)))


def _record(journal_dir: Path, entries: dict[str, dict]) -> None:
    def add(recorded: dict[str, dict]) -> None:
        for key, entry in entries.items():
            before = recorded.pop(key, {})
            recorded[key] = {**entry, _TOLD: _get_told(before)} if _get_told(before) else entry  # newest last
        for key in list(recorded)[: max(0, len(recorded) - _MAX_RECORDS)]:
            del recorded[key]

    update_records(Path(journal_dir) / HIDDEN_SECRETS_FILE, add)


def _to_notice(entry: dict) -> RecordedNotice:
    run = str(entry.get("run") or "")
    if "path" not in entry:
        can_keep = entry.get("can_keep")
        return RecordedNotice(run, can_keep=can_keep if isinstance(can_keep, bool) else None)
    line = entry.get("line")
    rules = tuple(str(rule) for rule in entry.get("rules") or ())
    return RecordedNotice(run, NoticeField(str(entry["path"]), rules, line if isinstance(line, int) else None))
