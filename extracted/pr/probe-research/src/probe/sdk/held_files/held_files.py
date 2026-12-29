"""FileHolds: the files one capture held back as possible keys, and those the run's keep-secrets reason let through."""

from __future__ import annotations

import os
import shlex
from collections.abc import Collection, Iterable
from dataclasses import dataclass
from typing import Any

from ...foundation.compat.compat import StrEnum
from ...generated.hold_reasons import describe_hold, quote_name
from .held_members import HeldMembers
from ..keep_secrets import KEEP_SECRETS_ENV, WITHHELD_PATH, get_keep_reason, use_keep_reason

#: `how` of a file let through at capture by the run's reason (`.probeallow` and `allow-file` are the other two).
KEPT_BY_REASON = "keep-secrets"
#: The server feature that lets those uploads name what had held the file.
KEPT_RULES_FEATURE = "scoped_upload_kept_rules"
#: The server feature that lets those uploads say an import brought the file, and what it takes of `meta.backfill`.
IMPORT_MARK_FEATURE = "scoped_upload_import_mark"
_NEEDED_MARK_KEYS = frozenset({"source_id", "relative_path", "content_hash"})
_IMPORT_MARK_KEYS = (*sorted(_NEEDED_MARK_KEYS), "tracker")
#: What a person or agent puts in place of the reason.
_WHY_SLOT = '--why "<why>"'
#: Most files one warning names; the record names all of them.
_NAMED_MAX = 10


class HoldCause(StrEnum):
    """What held the file: the record's `found_in`."""

    CONTENT = "content"
    SCAN_TIME = "scan_time"
    NAME = "name"
    PATH = "path"
    POLICY = "policy"


#: The record's `reason` for a file no check could read; every other cause is `secret`.
_UNREAD = {HoldCause.POLICY: "uninspectable", HoldCause.SCAN_TIME: "scan_budget"}


@dataclass(frozen=True)
class HeldFile:
    """One held file: where, which rule, which bytes; never a value."""

    #: As it is shown and stored: `mask_path` was applied.
    path: str
    cause: HoldCause
    rules: tuple[str, ...] = ()
    lines: tuple[int, ...] = ()
    #: None for a file held by its name (never read), and for a small code file (its digest could be guessed back).
    sha256: str | None = None
    size: int | None = None
    #: The check could not read it (a broken archive), so its rules name no key.
    is_unread: bool = False
    #: How long the unfinished scan ran.
    seconds: float | None = None
    #: What held a code file is in the lines its change removes, or may be: not in the file as it is now alone.
    is_in_removed: bool = False

    @property
    def reason(self) -> str:
        return _UNREAD[HoldCause.POLICY] if self.is_unread else _UNREAD.get(self.cause, "secret")
    #: The files inside a held archive that hold it back.
    members: HeldMembers = HeldMembers()

    def to_record(self) -> dict[str, Any]:
        """The snapshot's `skipped` entry, and an output row's `meta.withheld`."""
        return {
            "path": self.path,
            "reason": self.reason,
            "found_in": self.cause.value,
            **({"rules": list(self.rules)} if self.rules else {}),
            **({"lines": list(self.lines)} if self.lines else {}),
            **({"sha256": self.sha256} if self.sha256 else {}),
            **({"size": self.size} if self.size is not None else {}),
            **({"seconds": round(self.seconds, 2)} if self.seconds is not None else {}),
            **({"in_removed": True} if self.is_in_removed else {}),
            **self.members.to_record(),
        }

    @property
    def rule_names(self) -> tuple[str, ...]:
        return get_rule_names(self.to_record())

    def describe(self) -> str:
        """Why it was held, in words ("looks like a GitHub token, line 3")."""
        return describe_hold(self.to_record())


class FileHolds:
    """One capture's answer for each file a check found: hold it, or let it through because ``run`` (or this write)
    says to keep secrets. The reason is read once, so a capture never changes its mind halfway. ``uncovered``: paths the
    reason was not given for, as `HeldFile.path` has them."""

    def __init__(self, run: object = None, *, uncovered: Collection[str] = ()) -> None:
        self.why = get_keep_reason(run)
        self._uncovered = uncovered
        self.held: list[HeldFile] = []
        self.kept: list[HeldFile] = []

    def should_hold(self, found: HeldFile) -> bool:
        """True: leave the file out (it is in ``held`` now). False: send it (it is in ``kept``)."""
        is_held = self.why is None or found.path in self._uncovered
        (self.held if is_held else self.kept).append(found)
        return is_held

    def start_over(self) -> FileHolds:
        """Empty lists and the same reason: for a capture that is built again later, off the run's thread."""
        with use_keep_reason(self.why):
            return FileHolds()

    def describe_held(self) -> str:
        """`"config.json" (looks like a Probe key, line 1), ...`: every held file with its rule and lines."""
        return describe_files(self.held)


def describe_files(files: Iterable[HeldFile]) -> str:
    """Each file and why it is held, the first `_NAMED_MAX` of them."""
    named = [f"{quote_name(held.path)} ({held.describe()})" for held in files]
    more = f" (+{len(named) - _NAMED_MAX} more: `probe run check` lists them)" if len(named) > _NAMED_MAX else ""
    return ", ".join(named[:_NAMED_MAX]) + more


def get_rule_names(record: dict[str, Any]) -> tuple[str, ...]:
    """What held a recorded file, as names a header can carry: its rules, else its cause (a name, an unfinished scan;
    the opt-in policy's own rule is a sentence)."""
    cause = str(record.get("found_in") or HoldCause.NAME)
    if cause == HoldCause.POLICY:
        return ("opaque-policy",)
    return tuple(str(rule) for rule in record.get("rules") or ()) or (cause.replace("_", "-"),)


def make_kept_meta(why: str | None, rules: Iterable[str]) -> dict[str, Any]:
    """An uploaded row's `meta.kept`: why a held file went up, and what had held it. The server records the rules
    with the request's reason (`secrets.kept`)."""
    return {"why": why or "", "rules": list(dict.fromkeys(rules))}


def is_kept_meta(value: object) -> bool:
    """Is this what `make_kept_meta` makes?"""
    if not isinstance(value, dict) or set(value) != {"why", "rules"}:
        return False
    why, rules = value["why"], value["rules"]
    return isinstance(why, str) and isinstance(rules, list) and all(isinstance(rule, str) for rule in rules)


def get_kept_rules(meta: object) -> list[str]:
    """The rules in a file's `meta.kept` (`make_kept_meta`); [] when nothing had held it."""
    kept = meta.get("kept") if isinstance(meta, dict) else None
    rules = kept.get("rules") if isinstance(kept, dict) else None
    return rules if isinstance(rules, list) else []


def drop_kept(meta: dict[str, Any] | None) -> dict[str, Any] | None:
    """``meta`` without its `kept`; None when nothing else was in it."""
    return {key: value for key, value in (meta or {}).items() if key != "kept"} or None


def make_kept_field(client: Any, meta: object) -> dict[str, list[str]]:
    """`meta.kept` as an upload to a project, experiment or paper sends it, which takes no run's `meta`: top-level
    `kept_rules`; {} for an older server, which refuses the whole upload over a field it does not know."""
    rules = get_kept_rules(meta)
    return {"kept_rules": rules} if rules and client.supports_feature(KEPT_RULES_FEATURE) else {}


def make_scoped_fields(client: Any, meta: object) -> dict[str, Any]:
    """What an upload to a project, experiment or paper sends of a file's `meta`, which that door does not take whole:
    `kept_rules`, and `imported` (where a folder import found it, `meta.backfill`); each only to a server that knows it."""
    mark = meta.get("backfill") if isinstance(meta, dict) else None
    if not isinstance(mark, dict) or not _NEEDED_MARK_KEYS <= mark.keys() or not client.supports_feature(IMPORT_MARK_FEATURE):
        return make_kept_field(client, meta)
    return {**make_kept_field(client, meta), "imported": {key: mark[key] for key in _IMPORT_MARK_KEYS if key in mark}}


def make_allow_command(run: object, path: str) -> str:
    """The command that sends one held file. A masked path is not the file's: the caller types the real one."""
    shown = _quote_argument(path) if path == mask_path(path) and "<" not in path else "<the file's path>"
    return f"probe run allow-file {run or '<run>'} {shown} {_WHY_SLOT}"


def make_skip_command(run: object, path: str) -> str:
    """The command that leaves one held file out of the run for good. It takes the path as the run shows it."""
    return f"probe run allow-file {run or '<run>'} {_quote_argument(mask_path(path))} --skip"


def _quote_argument(path: str) -> str:
    """``path`` for a shell. One with a line break, a character that turns the text around or a backtick (it would
    end the command where a message shows it) is written as bytes, `$'a\\x0ab'`: one plain line that still runs."""
    if path.isprintable() and "`" not in path:
        return shlex.quote(path)
    return "$'" + "".join(
        char if char.isprintable() and char not in "`'\\" else "".join(f"\\x{byte:02x}" for byte in os.fsencode(char))
        for char in path
    ) + "'"


def describe_ways_out(run: object, path: str) -> str:
    """The two ways to send a held file, and what to do with a real key."""
    return (
        f"Not a key: `{make_allow_command(run, path)}` sends one, and {KEEP_SECRETS_ENV}=\"<why>\" on the job sends "
        f"them all. A real key: rotate it, and `{make_skip_command(run, path)}` leaves the file out for good."
    )


def mask_path(path: str | os.PathLike) -> str:
    """``path`` with what looks like a key in it replaced; a fixed label when that is not enough."""
    from .. import secret_gate
    from ..redaction import scrub_string

    raw = os.fspath(path)
    if not secret_gate.has_credential_in_path(raw):
        return raw
    masked = scrub_string(raw)
    return WITHHELD_PATH if secret_gate.has_credential_in_path(masked) else masked


def make_path_hold(path: str, *, checked: str | None = None, sha256: str | None = None, size: int | None = None) -> HeldFile | None:
    """The hold of a file whose path looks like it holds a key, or None. ``checked``: the path to check when it is
    longer than the one shown (the file's place on this machine)."""
    from ..secret_gate import _findings, has_credential_in_path

    looked_at = checked or path
    if not has_credential_in_path(looked_at):
        return None
    rules = tuple(dict.fromkeys(rule for found in _findings(looked_at) for rule in found))
    return HeldFile(mask_path(path), HoldCause.PATH, rules, sha256=sha256, size=size)


def find_policy_hold(path: str, raw: bytes, *, depth: int = 0, sha256: str | None = None) -> HeldFile | None:
    """The hold of a file `PROBE_ARTIFACT_OPAQUE_POLICY=block` keeps on this machine, or None. Asked whatever the
    keep-secrets switch says, so a file the switch lets through is recorded too. ``depth``: `find_hold_rule`'s."""
    from ..secret_gate import find_hold_rule

    with use_keep_reason(None):
        rule = find_hold_rule(raw, depth=depth)
    if rule is None:
        return None
    return HeldFile(mask_path(path), HoldCause.POLICY, (rule,), sha256=sha256, size=len(raw))


def is_block_policy_on() -> bool:
    """Is `PROBE_ARTIFACT_OPAQUE_POLICY=block` set, whatever the switch says? For a caller that reads a file only
    to ask `find_policy_hold`."""
    from ..secret_gate import policy

    return not policy().allow_opaque
