"""The record of why an agent's chats are stopped (`.disabled` in its capture tap's folder): since when, and every
reason, each ended only by its own cause. Its presence alone stops the tap; only Probe reads what it says.

Standard library only: the service reads it at every look. Writing it: `marker_file.py`.
"""

from __future__ import annotations

import enum
import json
import time
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from pathlib import Path

from probe.generated.transcript_switch import SwitchedBy, TranscriptState

MARKER_NAME = ".disabled"
#: The record's version. Version 1 held one off: `{"v":1,"state":"off","by","at"}`.
VERSION = 2
#: What an older CLI's sign-in wrote, byte for byte.
AWAITING_CONFIRMATION = "Awaiting confirmation in the Probe install wizard.\n"
#: What an older CLI's uninstall wrote.
OLD_UNINSTALL_TEXT = "disabled by probe uninstall"
#: How long a sign-in waits for its install at least (s), `install.attempt.FRESH_S`.
SIGN_IN_WAIT_S = 900.0
_TIME_FORMAT = "%Y-%m-%dT%H:%M:%SZ"


class StopKind(enum.Enum):
    """Why chats are stopped, and what alone ends it."""

    OFF = "off"
    """A sign-out, a key cancelled at the server, or somebody's choice in an older Probe: any start ends it, by lifting."""
    SIGN_IN = "sign_in"
    """A sign-in waits for the install it leads to: that install, or none came (`_is_left_behind`)."""
    REMOVED = "removed"
    """Probe was taken out of this agent: an install of this agent."""
    RUNS_ONLY = "runs_only"
    """This computer switches, or switched, to Runs only: an install on Full."""
    SIGNED_OUT = "signed_out"
    """A computer that shares this home folder signed out. The chats' folder is shared too, so a start elsewhere would
    send what is written there meanwhile: that computer's own sign-in, or an install somebody runs."""
    UNREADABLE = "unreadable"
    """The file is there and says nothing this version can read: an install of this agent. Never written."""


@dataclass(frozen=True)
class StopReason:
    """One reason, with only what its kind needs."""

    kind: StopKind
    #: OFF: who chose it, where an older Probe or the server says.
    by: SwitchedBy | None = None
    #: OFF: somebody chose it (an older CLI's words and a hand `touch` name nobody): told once when it ends.
    is_chosen: bool = False
    #: SIGN_IN: when the newest sign-in began to wait.
    since: str | None = None
    #: SIGNED_OUT: which computer (its device id).
    computer: str | None = None

    def to_json(self) -> dict:
        said = {"kind": self.kind.value}
        if self.kind is StopKind.OFF:
            said |= {"by": None if self.by is None else self.by.value, "chosen": self.is_chosen}
        elif self.kind is StopKind.SIGN_IN:
            said["since"] = self.since
        elif self.kind is StopKind.SIGNED_OUT:
            said["computer"] = self.computer
        return said


@dataclass(frozen=True)
class CaptureMarker:
    """What one agent's `.disabled` says. `at`: the earliest moment its chats stopped (ISO-8601 UTC), None where that is
    not known, which seals everything there is. No reason left: nothing stops it but its lift, which any start does."""

    at: str | None
    reasons: tuple[StopReason, ...] = ()

    @classmethod
    def load(cls, source: str) -> CaptureMarker | None:
        """`source`'s; None without one."""
        return cls.read(get_marker_path(source))

    @classmethod
    def read(cls, path: Path) -> CaptureMarker | None:
        """What `path` says; None for no file, UNREADABLE for one that cannot be read."""
        try:
            return cls.read_or_raise(path)
        except OSError:
            return cls(None, (StopReason(StopKind.UNREADABLE),))

    @classmethod
    def read_or_raise(cls, path: Path) -> CaptureMarker | None:
        """`read` for a writer: raises OSError where the file cannot be read, since what it says is not known. Every form
        there ever was: this record, version 1, an older CLI's words and a hand `touch`, which are dated by their file."""
        try:
            text = path.read_text(encoding="utf-8")
            written_at = to_iso(path.stat().st_mtime)
        except FileNotFoundError:
            return None
        except ValueError:  # bytes that are no text: read, and nothing this version knows
            return cls(None, (StopReason(StopKind.UNREADABLE),))
        if text.lstrip().startswith("{"):
            return _parse(text, written_at)
        if text == AWAITING_CONFIRMATION:
            return cls(written_at, (StopReason(StopKind.SIGN_IN, since=written_at),))
        if text.strip() == OLD_UNINSTALL_TEXT:
            return cls(written_at, (StopReason(StopKind.REMOVED),))
        return cls(written_at, (StopReason(StopKind.OFF, is_chosen=True),))

    def add(self, reason: StopReason, at: str | None) -> CaptureMarker:
        """This with one more reason, from `at` if that is earlier. The other reasons stay as they are."""
        if self.has(StopKind.UNREADABLE):
            return self  # it stops the chats, and only an install ends it: nothing of it may be written over
        since = None if self.at is None or at is None else min(self.at, at)
        same = next((one for one in self.reasons if (one.kind, one.computer) == (reason.kind, reason.computer)), None)
        if same is None:
            return CaptureMarker(since, (*self.reasons, reason))
        if reason.kind is StopKind.OFF:  # the first who chose it stays the one named
            first = same if same.is_chosen else reason
            reason = replace(reason, by=first.by, is_chosen=first.is_chosen)
        return CaptureMarker(since, tuple(reason if one is same else one for one in self.reasons))

    def end(self, *kinds: StopKind, computer: str | None = None) -> CaptureMarker:
        """This without the reasons of `kinds`; of SIGNED_OUT only `computer`'s, where one is named."""
        return replace(self, reasons=tuple(
            one for one in self.reasons
            if one.kind not in kinds or (computer is not None and one.computer not in (None, computer))))

    def has(self, kind: StopKind) -> bool:
        return any(one.kind is kind for one in self.reasons)

    @property
    def lasting(self) -> tuple[StopKind, ...]:
        """The reasons that no start ends."""
        return tuple(one.kind for one in self.reasons if _is_lasting(one))

    @property
    def state(self) -> TranscriptState:
        """What a person reads: off, or off until the install they signed in for."""
        is_off = any(self.has(kind) for kind in (StopKind.REMOVED, StopKind.RUNS_ONLY, StopKind.UNREADABLE))
        return TranscriptState.AWAITING_INSTALL if self.has(StopKind.SIGN_IN) and not is_off else TranscriptState.OFF

    @property
    def is_off(self) -> bool:
        return self.state is TranscriptState.OFF

    @property
    def is_chosen(self) -> bool:
        return any(one.is_chosen for one in self.reasons)

    @property
    def by(self) -> SwitchedBy | None:
        return next((one.by for one in self.reasons if one.by is not None), None)

    def to_json(self) -> dict:
        """`probe status --json`'s `transcript_off` object."""
        return {"by": None if self.by is None else self.by.value, "at": self.at,
                "reasons": [one.kind.value for one in self.reasons]}

    def to_text(self) -> str:
        """`state`, `by` and `at` are what a CLI from before the list reads: an off, and a chosen one it never ends by
        itself, so one that names nobody is a person's there."""
        by = self.by or (SwitchedBy.PERSON if self.is_chosen else None)
        record = {"v": VERSION, "state": TranscriptState.OFF.value, "by": None if by is None else by.value, "at": self.at,
                  "reasons": [reason.to_json() for reason in self.reasons]}
        return json.dumps(record, separators=(",", ":")) + "\n"


def get_marker_path(source: str) -> Path:
    from probe.foundation.harness_registry import get_registry

    capture = get_registry().get(source).capture
    if capture is None:
        raise ValueError(f"{source!r} has no capture tap")
    return capture.state_dir() / MARKER_NAME


def to_iso(timestamp: float) -> str:
    return datetime.fromtimestamp(timestamp, tz=timezone.utc).strftime(_TIME_FORMAT)


def to_epoch(at: str) -> float:
    return datetime.strptime(at, _TIME_FORMAT).replace(tzinfo=timezone.utc).timestamp()


def _parse(text: str, written_at: str) -> CaptureMarker:
    """A record; one this version cannot read in full (torn, a newer Probe's) is UNREADABLE, since nobody knows when."""
    try:
        raw = json.loads(text)
        at = _read_time(raw.get("at"))
        if raw["state"] != TranscriptState.OFF.value:
            raise ValueError("no off")
        if raw.get("v") == VERSION:
            return CaptureMarker(at, tuple(_parse_reason(one) for one in raw["reasons"]))
        if raw.get("v") in (None, 1):
            by = raw.get("by")
            return CaptureMarker(at or written_at, (StopReason(StopKind.OFF, by=_read_chooser(by), is_chosen=by is not None),))
    except (ValueError, KeyError, TypeError, AttributeError):
        pass
    return CaptureMarker(None, (StopReason(StopKind.UNREADABLE),))


def _parse_reason(raw: dict) -> StopReason:
    """Raises where a kind, or what it needs, cannot be read."""
    kind = StopKind(raw["kind"])
    if kind is StopKind.OFF:
        return StopReason(kind, by=_read_chooser(raw.get("by")), is_chosen=raw.get("chosen") is True)
    if kind is StopKind.SIGN_IN:
        return StopReason(kind, since=_read_time(raw.get("since")))
    if kind is StopKind.SIGNED_OUT:
        return StopReason(kind, computer=str(raw["computer"]))
    return StopReason(kind)


def _read_chooser(value: object) -> SwitchedBy | None:
    return SwitchedBy(value) if value in {member.value for member in SwitchedBy} else None


def _read_time(value: object) -> str | None:
    """`value` where it is an ISO-8601 UTC second: it goes to the server as is, which refuses any other."""
    try:
        datetime.strptime(str(value), _TIME_FORMAT)
    except ValueError:
        return None
    return str(value)


def _is_lasting(reason: StopReason) -> bool:
    if reason.kind is StopKind.OFF:
        return False
    if reason.kind is StopKind.SIGN_IN:
        return not _is_left_behind(reason)
    if reason.kind is StopKind.SIGNED_OUT:
        from probe.foundation.device_identity import load_device_instance_id

        return reason.computer != load_device_instance_id()
    return True


def _is_left_behind(wait: StopReason) -> bool:
    """Did this sign-in's install never come: it waited before an update brought this version, its time over?"""
    from probe.foundation.service_api.moves_owed import UPDATED_AT, load_update_state

    updated_at = load_update_state().get(UPDATED_AT)
    if wait.since is None or not isinstance(updated_at, (int, float)) or isinstance(updated_at, bool):
        return False
    began = to_epoch(wait.since)
    return began < updated_at and time.time() - began >= SIGN_IN_WAIT_S
