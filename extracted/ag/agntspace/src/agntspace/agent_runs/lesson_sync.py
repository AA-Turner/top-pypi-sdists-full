"""Sync a repository-owned, readable JSON mirror. Never stage, commit, push or edit source notes."""

from __future__ import annotations

import json
import os
import re
import tempfile
from pathlib import Path

from .lesson_registry import LessonRegistry, content, key, validate_text
from .prevention_runtime import digest, git, origin, read_files
from .repeats import LESSON_ENTRIES_MAX, LESSON_TEXT_MAX, LESSONS_LEARNED, parse_lessons

MIRROR = ".agntspace-lessons.json"


def native_entries():
    head = git("rev-parse", "HEAD").decode().strip()
    paths = {
        p.decode()
        for p in git(
            "ls-tree",
            "--full-tree",
            "-r",
            "--name-only",
            "-z",
            head,
            "--",
            "tasks/lessons.md",
            "tasks/archive",
            "docs/lessons",
            LESSONS_LEARNED,
        ).split(b"\0")
        if re.fullmatch(
            rb"docs/LESSONS_LEARNED\.md|tasks/(?:lessons|archive/lessons-\d{4}-\d\d)\.md|docs/lessons/[^_/][^/]*\.md", p
        )
        and p.lower() != b"docs/lessons/readme.md"
    }
    if len(paths) > 5000:
        raise ValueError("Too many lesson files")
    texts = read_files(head, paths)
    if any(len(text.encode()) > LESSON_TEXT_MAX for text in texts.values()):
        raise ValueError("A lesson file exceeds the source size limit")
    entries = parse_lessons([(p, t, p.startswith("tasks/")) for p, t in sorted(texts.items())])
    if LESSONS_LEARNED in texts and not any(e["path"] == LESSONS_LEARNED for e in entries):
        raise ValueError("Unsupported or incomplete docs lesson inventory")
    if len(entries) >= LESSON_ENTRIES_MAX:
        raise ValueError("Source inventory may be incomplete")
    return entries


def render_mirror(repo, known):
    output = dict(
        repo=key(repo),
        format=1,
        lessons=[
            dict(id=uid, base=digest(content(row)), **content(row))
            for uid, row in sorted(known.items())
            if row["state"] != "retired"
        ],
    )
    payload = (json.dumps(output, indent=2, ensure_ascii=False) + "\n").encode()
    if len(payload) > LESSON_TEXT_MAX:
        raise ValueError("Lesson mirror too large")
    return payload, len(output["lessons"])


def snapshot(path: Path):
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise ValueError("Expected a regular lesson mirror")
    if not path.exists():
        return None
    if path.stat().st_size > 32_000_000:
        raise ValueError("Lesson mirror too large")
    return path.read_bytes()


def sync(registry: LessonRegistry, repo: str, *, apply=False, resolutions=None):
    if origin() not in {key(repo), *registry.aliases(repo)}:
        raise ValueError("Git origin does not match the repository")
    root = Path(git("rev-parse", "--show-toplevel").decode().strip())
    target = root / MIRROR
    raw = snapshot(target)
    doc = json.loads(raw) if raw is not None else dict(repo=key(repo), format=1, lessons=[])
    if (
        not isinstance(doc, dict)
        or doc.get("repo") != key(repo)
        or doc.get("format") != 1
        or not isinstance(doc.get("lessons"), list)
    ):
        raise ValueError("Wrong mirror format or repository")
    entries = native_entries()
    conflicts = []
    pulled = 0
    resolutions = resolutions or {}
    with registry.transaction(repo, preview=not apply) as tx:
        added = tx.native(entries)
        tx.db.execute("SAVEPOINT mirror")
        known = {r["id"]: r for r in tx.all()}
        seen = set()
        for item in doc["lessons"]:
            if not isinstance(item, dict) or not isinstance(item.get("id"), str):
                raise ValueError("Expected a lesson with an ID")
            uid = item["id"]
            if uid in seen or not re.fullmatch(r"L-[a-f0-9]{20}|U-[a-f0-9]{32}", uid):
                raise ValueError("Duplicate or invalid lesson ID")
            seen.add(uid)
            validate_text(item)
            row = known.get(uid)
            incoming = content(item)
            base = item.get("base")
            if not row:
                if not uid.startswith("U-"):
                    raise ValueError("Import the source catalog before syncing this mirror")
                known[uid] = tx.save(
                    dict(
                        id=uid, **incoming, origin="mirror", source={"repo": repo}, state="review"
                    ),
                    "mirror",
                )
                pulled += 1
                continue
            current = content(row)
            if incoming == current or digest(incoming) == base:
                continue
            if row["state"] == "retired" or row.get("incoming"):
                conflicts.append(
                    dict(id=uid, reason="Review the original or canonical record first")
                )
                continue
            if base != digest(current):
                token = digest([uid, base, row["version"], incoming, current])
                choice = resolutions.get(token)
                if choice == "central":
                    continue
                if choice != "repository":
                    conflicts.append(
                        dict(id=uid, token=token, central=current, repository=incoming)
                    )
                    continue
            row.update(incoming, state="review")
            tx.save(row, "mirror")
            pulled += 1
        if any(row.get("incoming") for row in known.values()):
            conflicts.extend(
                dict(id=row["id"], reason="Resolve source edits in Lessons")
                for row in known.values()
                if row.get("incoming")
            )
        if conflicts:
            tx.db.execute("ROLLBACK TO mirror")
            return dict(
                repo=repo, applied=False, source_changes=added if apply else 0, conflicts=conflicts
            )
        payload, exported = render_mirror(repo, known)
        # A Git checkout may have CRLF. Keep raw bytes for the race check below.
        changed = raw is None or payload != raw.replace(b"\r\n", b"\n")
        if apply:
            tx.db.execute(
                "UPDATE repositories SET synced=CURRENT_TIMESTAMP WHERE repo=?", (tx.repo,)
            )
            if changed:
                with tempfile.NamedTemporaryFile(dir=root, delete=False) as f:
                    temp = Path(f.name)
                    f.write(payload)
                try:
                    if snapshot(target) != raw:
                        raise ValueError("Mirror changed during sync")
                    os.replace(temp, target)
                finally:
                    temp.unlink(missing_ok=True)
        return dict(
            repo=repo,
            applied=apply,
            conflicts=[],
            source_changes=added,
            imported=pulled,
            exported=exported,
            changed=changed,
            file=MIRROR,
            restored=sorted(
                uid
                for uid, row in known.items()
                if raw is not None and uid not in seen and row["state"] != "retired"
            ),
        )
