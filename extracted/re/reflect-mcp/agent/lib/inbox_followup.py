# @scry.entry
# id: code.inbox-followup-writer~2e78e468
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:inbox", "inbox", "topic:followup", "followup",
#        "topic:runtime", "runtime", "scope:runtime"]
# summary: >
#   The one writer of the followup a consumed inbox message gets, and the
#   rule for which folders hold an instance's unread mail. The BOOT sweep
#   (agent/runtime/wake.py) and `reflect inbox consume --id` both call it.
#   Also: auto-created followup, followup banner, inbox sweep, consume by
#   id, routing-n0, instance inbox, from main note.
# rationale: >
#   Two writers of the same file would drift, and a message consumed in the
#   middle of a wake with no followup is work that disappears.
# applies: >
#   changing the text of an auto-created followup, changing which folders a
#   wake reads its mail from, adding a way to consume a message
# seeded_questions:
#   - "Where is the auto-created followup written?"
#   - "Which inbox folders does instance 0 read?"
#   - "inbox consume by id followup writer"
# @scry.entry.end
"""Followup written when an inbox message is consumed
(design.addendum-one-send~6f605947, unit U2)."""
from __future__ import annotations

import re
from pathlib import Path

from agent.lib.inbox_protocol import RETIRED_KINDS, gets_followup, read_kind


def unread_sources(instance_dir: Path, track_dir: Path, instance: int) -> list[tuple[Path, Path]]:
    """(folder, its consumed folder) for each folder holding unread mail of
    this instance: what its BOOT sweep reads.

    ``instance_dir`` is ``track_dir`` for instance 0 and
    ``track_dir/.instances/<n>`` otherwise. On multi-instance tracks the
    dispatcher moves instance 0's mail to ``inbox/.routing-n0/``, so that a
    message still in ``inbox/`` waits for the next routing pass. A paused
    track gets no routing pass, so instance 0 reads ``inbox/`` there too.
    """
    from agent.runtime.track_flags import is_manual  # noqa: PLC0415

    inbox = instance_dir / "inbox"
    routing_n0 = inbox / ".routing-n0"
    folders = [inbox]
    if instance == 0 and routing_n0.is_dir():
        folders = [routing_n0, inbox] if is_manual(track_dir) else [routing_n0]
    if instance == 0:
        folders.append(inbox / "from-originator")  # pre-P9 folder
    return [(f, f / ".consumed") for f in folders]


def settle_reused_names(folder: Path, consumed: Path) -> list[Path]:
    """Deal with unread files whose name was already read. Call before
    reading ``folder``.

    A sender or a session that writes to the old path of a message the track
    has read makes such a file. No sweep took it, yet it counted as unread
    mail for ever: the track was woken again and again, and held the oldest
    place in the wake cap's queue. A copy with the same text moves back over
    the read one. A file whose text differs has not been read, so it gets a
    name of its own (``<name>-rewritten.md``) and is then read like any new
    message; the read copy stays as the record. An unfinished file is left.

    Returns the renamed files.
    """
    from agent.runtime.inbox_ready import is_unfinished  # noqa: PLC0415

    renamed: list[Path] = []
    for path in sorted(folder.glob("*.md")):
        read = consumed / path.name
        try:
            if not read.is_file() or is_unfinished(path):
                continue
            if path.read_bytes() == read.read_bytes():
                path.replace(read)
                continue
            k = 1
            while True:
                suffix = "-rewritten" if k == 1 else f"-rewritten-{k}"
                new = folder / f"{path.stem}{suffix}.md"
                if not new.exists() and not (consumed / new.name).exists():
                    break
                k += 1
            path.rename(new)
            renamed.append(new)
        except OSError:
            continue  # moved by someone else, or unreadable: the next read
    return renamed


def consumed_dirs(instance_dir: Path, instance: int) -> list[Path]:
    """Every folder holding mail this instance has read."""
    inbox = instance_dir / "inbox"
    dirs = [inbox / ".consumed"]
    if instance == 0:
        dirs += [inbox / sub / ".consumed" for sub in (".routing-n0", "from-originator")]
    return dirs


def parse_frontmatter(inbox_file: Path) -> dict:
    """Parse YAML frontmatter from an inbox file.

    Returns the parsed dict, or {} if no frontmatter or parse error.
    Frontmatter is the YAML block between the first two '---' lines.
    """
    try:
        text = inbox_file.read_text(errors="replace")
        if not text.startswith("---"):
            return {}
        rest = text[3:]  # skip opening ---
        idx = rest.find("---")
        if idx < 0:
            return {}
        import yaml
        return yaml.safe_load(rest[:idx]) or {}
    except Exception:
        return {}


def followup_banner(fm: dict, name: str, *, at_boot: bool = True) -> str:
    """The banner at the top of an auto-created followup. ``fm`` is the
    consumed message's frontmatter and ``name`` the followup's file name.

    Three forms (design.plan-format-and-dispatch~ca6b5fd3, unit P24). A
    plan unit's own message says to close with ``--landed`` or
    ``--failed`` and not to move the file: a unit's followup moved to
    ``.completed/`` has no outcome in the plan ledger, and the units that
    wait on it are never released. An addendum to a unit says to close
    with the plain command. Every other message is closed with the same
    command once its work is done (unit P28).
    """
    written = (
        "> This file was written by the wake-loop at inbox-consume\n"
        "> time (BOOT phase), before agent reasoning began.\n"
        if at_boot else
        "> This file was written by `reflect inbox consume --id` when\n"
        "> the message was read.\n"
    )
    head = (
        "> **AUTO-CREATED FOLLOWUP — read before acting**\n"
        ">\n"
        f"{written}"
        ">\n"
        "> Empty Progress = work NOT yet started, not stalled\n"
        "> prior work from a previous wake.\n"
        ">\n"
    )
    unit = fm.get("plan") and fm.get("unit")
    if unit and fm.get("addendum"):
        return head + (
            f"> Action: this is an addendum to plan unit {fm.get('unit')}.\n"
            "> Read it with the unit's own followup. When it is taken in,\n"
            "> close it with\n"
            f"> `reflect followup close {name}`\n"
        )
    if unit:
        return head + (
            f"> Action: this is plan unit {fm.get('unit')}. When its work is\n"
            "> on main, close it with\n"
            f"> `reflect followup close {name} --landed`\n"
            "> If the unit cannot be delivered, close it with\n"
            f"> `reflect followup close {name} --failed \"<why>\"`\n"
            "> Do not move this file to followup/.completed/ yourself: a\n"
            "> unit closed that way has no outcome, and the units that\n"
            "> wait on it are never released.\n"
        )
    return head + (
        "> Action: verify the work described below is complete,\n"
        "> then close it with\n"
        f"> `reflect followup close {name}`\n"
    )


def from_main_note(fm: dict, track: str) -> str:
    """Lines added to an auto-created followup when its message says ``from: main``.

    A control session that writes a directive file by hand sometimes copies
    ``from: main`` from an older one. ``main`` is paused and never reads its
    inbox, so the note tells the wake where its callbacks go. Empty for
    every other sender, and for the ``main`` track's own mail.
    """
    if track == "main" or str(fm.get("from") or "").strip() != "main":
        return ""
    return (
        ">\n"
        "> This message says `from: main`. `main` is paused and is no longer\n"
        "> the control session's address. Send the readback and every\n"
        "> callback for this message to `originator`.\n"
    )


def write_followup(
    message: Path,
    *,
    followup_dir: Path,
    consumed_dir: Path,
    track: str,
    fm: dict,
    now_ts: str,
    at_boot: bool = True,
) -> Path | None:
    """Write the followup for ``message``, which the caller then moves to
    ``consumed_dir``. Call before the move, so that a crash between the two
    leaves the message unread.

    Returns the file written, or None when none is due: the kind gets no
    followup, or one for this message already exists. Raises OSError when
    the message cannot be read or the followup cannot be written; the caller
    must then leave the message where it is.
    """
    slug = message.stem
    if not gets_followup(fm.get("kind")) or any(followup_dir.glob(f"*{slug}.md")):
        return None
    body = message.read_text(errors="replace")
    raw_kind = str(fm.get("kind") or "").strip().lower()
    if raw_kind in RETIRED_KINDS:
        # The copy says what the message is read as; the message file keeps
        # its own line.
        body = re.sub(r"(?m)^kind:.*$", f"kind: {read_kind(raw_kind)}", body, count=1)
    path = followup_dir / f"{now_ts}-{slug}.md"
    followup_dir.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f"---\n"
        f"consumed_from: {consumed_dir / message.name}\n"
        f"consumed_at: {now_ts}\n"
        f"msg_id: {slug}\n"
        f"status: open\n"
        f"provenance: auto-created\n"
        f"---\n\n"
        f"# Followup: {slug}\n\n"
        f"{followup_banner(fm, path.name, at_boot=at_boot)}"
        f"{from_main_note(fm, track)}\n"
        f"{body}\n\n"
        f"## Progress\n\n"
        f"(empty on creation)\n\n"
        f"## Remaining\n\n"
        f"(populated as items ship)\n"
    )
    return path
