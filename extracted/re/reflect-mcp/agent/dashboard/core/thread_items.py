"""The action items behind the Threads view: which followup each one
blocks, its `work`, and whether it is deferred now (directives e73b46b8,
59cfdfeb, 9a625e4d): the registry's requests, and the item files closed
before the move. An item file is parsed once per change."""
from __future__ import annotations

import os
from pathlib import Path

from agent.cli.ops import action_answer, action_item as ai, action_requests
from agent.cli.ops.followup import _parse_yaml_fm

# path -> ((mtime_ns, size), header fields)
_cache: dict[str, tuple[tuple[int, int], dict]] = {}


def _head(path: str, stamp: tuple[int, int]) -> dict | None:
    hit = _cache.get(path)
    if hit is None or hit[0] != stamp:
        try:
            hdr, _ = _parse_yaml_fm(Path(path).read_text(errors="replace"))
        except OSError:
            return None
        hit = _cache[path] = (stamp, hdr)
    return hit[1]


def read(tracks_dirs: set[Path]) -> tuple[dict[str, list[dict]], list[str]]:
    """({followup ref "fu:<track>/<name>": its items, oldest first}, the
    stamp parts). Withdrawn items are left out."""
    by_ref: dict[str, list[dict]] = {}
    parts: list[str] = []
    for root in sorted(tracks_dirs):
        done_dir = root / ai.ORIGINATOR / "followup" / ".completed"
        for folder, done in ((done_dir.parent, False), (done_dir, True)):
            try:
                with os.scandir(folder) as it:
                    entries = sorted((e for e in it if e.name.endswith(".md")
                                      and ai._ITEM_NAME_RE.search(e.name)), key=lambda e: e.name)
            except OSError:
                continue
            for e in entries:
                try:
                    st = e.stat()
                except OSError:
                    continue
                hdr = _head(e.path, (st.st_mtime_ns, st.st_size))
                ref = hdr.get("followup") if hdr else None
                if not ref or (done and hdr.get("outcome_kind") in ("withdrawn",
                                                                    action_requests.MOVED)):
                    continue
                deferred = not done and action_answer.is_deferred(hdr.get("deferred_until"))
                parts.append(f"item:{e.path}:{st.st_mtime_ns}:{int(deferred)}")
                by_ref.setdefault(str(ref), []).append({
                    "number": hdr.get("item"), "open": not done, "deferred": deferred,
                    "work": hdr.get("work") or None, "at": ai._utc_text(hdr.get("created_at"))})
        for ref, row, part in action_requests.thread_rows(root):
            parts.append(part)
            by_ref.setdefault(ref, []).append(row)
    for rows in by_ref.values():
        rows.sort(key=lambda r: (r["at"], str(r["number"])))
    return by_ref, parts


def reset() -> None:
    _cache.clear()
