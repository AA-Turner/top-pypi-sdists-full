# @scry.entry
# id: code.install-hold~e4b08f89
# kind: code
# status: active
# weight: 0.75
# tags:
#   - "topic:install-id"
#   - "install-id"
#   - "topic:dispatcher"
#   - "dispatcher"
#   - "topic:code-instance-split"
#   - "code-instance-split"
# summary: >
#   What the dispatcher and the wake supervisor do when the instance is on
#   a machine that has not claimed it: start no wake, and ask the
#   originator once, with one pick (move or fork). The pick's answer, or
#   `reflect install claim`, ends the hold. The hold is remembered in
#   agent/runtime/state/install-hold.json (gitignored). No install.yaml,
#   or a file that cannot be read, holds nothing. Also: copied machine,
#   dispatch.halted mode=install-hold, machine id mismatch, no wake starts,
#   action item, CS14.
# rationale: >
#   An unattended copy cannot be asked at a terminal, and must not run
#   wakes under the other machine's name while it waits.
# applies: >
#   finding why no wake starts on a new or copied machine, changing what a
#   held instance still does, changing the move-or-fork action item
# seeded_questions:
#   - "Why does the dispatcher print dispatch.halted mode=install-hold?"
#   - "Why are no wakes firing after moving reflect to a new machine?"
#   - "move or fork action item install hold"
# depends_on:
#   - "code.install-id~15d352f6"
# @scry.entry.end
"""Hold wakes while the instance is on a machine that has not claimed it
(design.reflect-code-instance-split, section 18.1)."""
from __future__ import annotations

import fcntl
import json
import os
import sys
from contextlib import contextmanager
from pathlib import Path

from agent.lib import install_id as iid

HOLD_REL = Path("agent/runtime/state/install-hold.json")
_LOCK_REL = Path("agent/runtime/state/install-hold.lock")
CHOICES = ("move", "fork")      # the order of the item's options

_NEED = "Reflect started on another machine: was the instance moved or forked?"


def hold_file(root: Path) -> Path:
    return Path(root) / HOLD_REL


def read_hold(root: Path) -> dict | None:
    try:
        data = json.loads(hold_file(root).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


@contextmanager
def _locked(root: Path):
    path = Path(root) / _LOCK_REL
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        yield


def _warn(text: str) -> None:
    print(f"install-hold: {text}", file=sys.stderr, flush=True)


def _body(st: iid.State) -> str:
    return "\n".join([
        f"Install {st.install_id} was last claimed by machine {st.claimed_by} and is now "
        f"running on machine {st.machine}. No wake starts here until you say which it is.",
        "",
        "Move: the same install on new hardware. The id stays. Shut the old copy off "
        "first, because two machines with one id would write wakes under one name.",
        "",
        "Fork: a second install made from a copy. It gets a new id, and the wakes that "
        "came with the folder stay the old install's.",
        "",
        "Answer here, or run `reflect install claim --move` or "
        "`reflect install claim --fork` on this machine.",
    ])


def _file_item(root: Path, st: iid.State) -> int | None:
    """One pick for the originator; its question number, or None."""
    from agent.cli.ops import action_item

    res = action_item.create_items(
        [{"need": _NEED, "need_type": "pick", "body": _body(st),
          "options": ["a=Move: the same install on a new machine, the old one is off",
                      "s=Fork: a second install, give this one a new id"],
          "no_link_needed": "the choice is about this machine, not a document"}],
        tracks_dir=Path(root) / "agent" / "runtime" / "tracks",
        questions_root=Path(root),
    )
    if not res.get("ok"):
        _warn(f"the action item was not filed: {res.get('message')}")
        return None
    return next(iter(res["questions"].values()))


def _picked(root: Path, n: int) -> str | None:
    """"move" or "fork" when the originator answered the item with that
    option.  Words, or a closed item, choose nothing."""
    from agent.cli.ops import action_requests as reg

    doc = reg.doc_of(Path(root), n)
    if not doc or doc.get("state") != "answered":
        return None
    kind, letters, _note = reg.outcome_of(doc)
    if kind != "letter":
        return None
    by_key = dict(zip([o["key"] for o in doc.get("options") or []], CHOICES))
    return by_key.get(letters)


def settle(root: Path) -> None:
    """The instance is claimed: close the item and forget the hold."""
    hold = read_hold(root)
    if hold is None:
        return
    n = hold.get("question")
    if n is not None:
        try:
            from agent.cli.ops import action_requests as reg
            from agent.lib import question_delivery, questions

            doc = reg.doc_of(Path(root), n)
            state = (doc or {}).get("state")
            if state == "open":
                questions.withdraw(n, reason="moot", why="the instance was claimed",
                                   root=Path(root))
            elif state == "answered":
                question_delivery.record_note(
                    n, "no-action", "reflect claimed the instance; no track has to act",
                    root=Path(root))
        except Exception as exc:  # noqa: BLE001 - a registry fault never keeps a hold
            _warn(f"question {n} was not closed: {exc}")
    hold_file(root).unlink(missing_ok=True)


def held(root: Path, *, dry_run: bool = False) -> bool:
    """Whether no wake may start here.  Files the one action item on the way,
    applies its answer, and clears a hold that has ended.  Any fault in the
    check itself reads as "not held": it must not stop every wake by itself.
    A fault after a mismatch is seen keeps the hold."""
    try:
        st = iid.state(root)
    except Exception as exc:  # noqa: BLE001
        _warn(f"the check failed, holding nothing: {exc}")
        return False
    if st.status != iid.MISMATCH:
        if st.status == iid.UNKNOWN:
            _warn(f"cannot compare machine ids, holding nothing: {st.detail}")
        elif st.status == iid.MATCH and not dry_run and hold_file(root).exists():
            try:
                with _locked(root):
                    settle(root)
            except Exception as exc:  # noqa: BLE001
                _warn(f"the ended hold was not cleared: {exc}")
        return False
    if dry_run:
        return True
    try:
        with _locked(root):
            return _keep(root, iid.state(root))
    except Exception as exc:  # noqa: BLE001
        _warn(f"holding; the hold could not be recorded: {exc}")
        return True


def _keep(root: Path, st: iid.State) -> bool:
    if st.status != iid.MISMATCH:       # claimed while we waited for the lock
        settle(root)
        return False
    hold = read_hold(root) or {}
    if (hold.get("claimed_by"), hold.get("machine")) != (st.claimed_by, st.machine):
        hold = {"install_id": st.install_id, "claimed_by": st.claimed_by,
                "machine": st.machine, "question": None}
    n = hold.get("question")
    if n is None:
        hold["question"] = _file_item(root, st)
    else:
        choice = _picked(root, n)
        if choice:
            iid.claim(root, choice)
            settle(root)
            return False
    path = hold_file(root)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(hold) + "\n", encoding="utf-8")
    os.replace(tmp, path)
    return True
