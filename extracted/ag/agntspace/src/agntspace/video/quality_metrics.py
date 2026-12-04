"""Proof of improvement (VID1-10): four numbers per video and over time, and
the golden set compared blind.

The four numbers (spec 4.11), each computed from what the person actually
did, never from what the agent said:

* **First-draft acceptance** — of the cuts, visuals and effects the agent
  proposed in this project, the share the person left unchanged: proposed
  items in the head edit minus the person's correction rows for them.
* **Repeated corrections** — corrections in this project the person had
  already made in an earlier project (same kind, same template, effect or
  reason). The target is zero: each one is a lesson the system did not keep.
* **Gate catch rate** — defects the quality gate found, against the gate's
  plus the person's (applied review comments about a visual, effect, layout
  or caption). Reported as not measured when the gate's tables do not exist.
* **Unrequested changes** — items the editor changed in a review revision
  that no comment in that request was about.

Each number says how it was measured; a number with nothing to count is
``None`` with a reason, never zero (Rule 20).

The **golden set** is a list of projects the person marked as briefs, each
with a baseline render. After a skill changes, a new render of a brief is
compared with its baseline side by side, unlabelled and in random order; the
person picks. Every comparison records the content hash of the video skills
at that moment, so results group by skill revision.
"""

from __future__ import annotations

import hashlib
import secrets
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

__all__ = ["GoldenError", "GoldenService", "project_numbers", "trend"]

_ITEM_KINDS = ("overlay", "effect", "layout", "caption")  # arch:deterministic — review target kinds a viewer sees
_SKILLS = ("video-cut", "video-visuals", "video-revise")  # arch:deterministic — the skills whose revisions the golden set compares


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _ratio(num: int, den: int) -> float | None:
    return round(num / den, 3) if den else None


async def _table_exists(store: Any, name: str) -> bool:
    row = await store._one("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (name,))
    return bool(row)


def _proposed(doc: dict[str, Any]) -> dict[str, int]:
    cuts = sum(1 for c in doc.get("cuts") or [] if any(a != "user" for a in (c.get("authors") or [c.get("author")])))
    overlays = sum(1 for o in doc.get("overlays") or [] if o.get("author") == "agent")
    effects = sum(1 for e in [*(doc.get("effects") or []), *(doc.get("layouts") or [])] if e.get("author") == "agent")
    return {"cuts": cuts, "overlays": overlays, "effects": effects}


async def _corrections(store: Any, pid: str | None = None) -> list[dict[str, Any]]:
    """Every correction row as ``(project, kind, key, created_at)``."""
    where, args = ("WHERE video_project_id = ?", (pid,)) if pid else ("", ())
    out: list[dict[str, Any]] = []
    for p, a, r, c in await store._all(
            f"SELECT video_project_id, action, reason, created_at FROM video_cut_corrections {where}", args):  # noqa: S608
        if a in ("restored", "recut", "adjusted"):
            out.append({"project": p, "kind": "cut", "key": f"cut:{r}", "created_at": c})
    for p, a, t, c in await store._all(
            f"SELECT video_project_id, action, template, created_at FROM video_overlay_corrections {where}", args):  # noqa: S608
        if a in ("removed", "edited"):
            out.append({"project": p, "kind": "overlay", "key": f"overlay:{a}:{t}", "created_at": c})
    for p, a, t, c in await store._all(
            f"SELECT video_project_id, action, effect_type, created_at FROM video_effect_corrections {where}", args):  # noqa: S608
        if a in ("removed", "edited"):
            out.append({"project": p, "kind": "effect", "key": f"effect:{a}:{t}", "created_at": c})
    return out


def _changed_ids(before: dict[str, Any], after: dict[str, Any]) -> tuple[set[str], bool]:
    """Ids of overlays/effects/layouts that differ between two documents, and
    whether the cuts differ."""
    changed: set[str] = set()
    for key in ("overlays", "effects", "layouts"):
        a = {i["id"]: i for i in before.get(key) or [] if "id" in i}
        b = {i["id"]: i for i in after.get(key) or [] if "id" in i}
        changed |= {i for i in a.keys() | b.keys() if a.get(i) != b.get(i)}
    return changed, (before.get("cuts") or []) != (after.get("cuts") or [])


async def project_numbers(svc: Any, pid: str) -> dict[str, Any]:
    store = svc.store
    head = await store.head_revision(pid)
    doc = (head or {}).get("document") or {}
    proposed = _proposed(doc)
    mine = await _corrections(store, pid)
    total_proposed = sum(proposed.values())
    changed = min(len(mine), total_proposed)
    first = {"value": _ratio(total_proposed - changed, total_proposed), "proposed": proposed, "changed": changed,
             "how": "Agent-proposed cuts, visuals and effects in the current edit, less the ones you corrected."}
    if not total_proposed:
        first["why_none"] = "The agent has proposed nothing in this project yet."

    earlier_keys: dict[str, str] = {}
    for row in await _corrections(store):
        if row["project"] != pid:
            prev = earlier_keys.get(row["key"])
            if prev is None or row["created_at"] < prev:
                earlier_keys[row["key"]] = row["created_at"]
    # Timestamps are to the second: a correction made in another project in
    # the same second still came first (it is not from this project).
    repeats = [r for r in mine if r["key"] in earlier_keys and earlier_keys[r["key"]] <= r["created_at"]]
    repeated = {"value": len(repeats), "keys": sorted({r["key"] for r in repeats}),
                "how": "Corrections here that you had already made in an earlier project. The target is zero."}

    found = (await store._one(
        "SELECT COUNT(*) FROM video_review_comments WHERE video_project_id = ? AND status = 'applied' "
        f"AND target_kind IN ({','.join('?' * len(_ITEM_KINDS))})", (pid, *_ITEM_KINDS)))[0]
    if await _table_exists(store, "video_quality_findings"):
        caught = (await store._one("SELECT COUNT(*) FROM video_quality_findings WHERE video_project_id = ?", (pid,)))[0]
        gate = {"measured": True, "value": _ratio(int(caught), int(caught) + int(found)), "caught": int(caught),
                "found_by_you": int(found),
                "how": "Defects the quality gate found, against those plus the ones you pointed out in review."}
        if not caught and not found:
            gate["why_none"] = "No defects were found yet, by the gate or by you."
    else:
        gate = {"measured": False, "value": None, "found_by_you": int(found),
                "why_none": "The quality gate is not installed in this version, so its catches cannot be counted."}

    unrequested = 0
    requests = await store._all(
        "SELECT id, base_revision, result_revision, comment_ids FROM video_review_requests WHERE video_project_id = ? "
        "AND result_revision IS NOT NULL", (pid,))
    import json

    for _rid, base, result, ids_json in requests:
        before = await store.get_revision(pid, int(base)) if base is not None else None
        after = await store.get_revision(pid, int(result))
        if before is None or after is None:
            continue
        ids = json.loads(ids_json or "[]")
        targets = await store._all(
            f"SELECT target_kind, target_id FROM video_review_comments WHERE video_project_id = ? "  # noqa: S608
            f"AND id IN ({','.join('?' * len(ids))})", (pid, *ids)) if ids else []
        targeted = {t for _k, t in targets if t}
        cut_asked = any(k == "cut" for k, _t in targets)
        changed_ids, cuts_changed = _changed_ids(before["document"], after["document"])
        unrequested += len(changed_ids - targeted) + (1 if cuts_changed and not cut_asked else 0)
    unreq = {"value": unrequested if requests else None, "requests": len(requests),
             "how": "Things the editor changed in a review revision that no comment in that request was about."}
    if not requests:
        unreq["why_none"] = "No review request has been answered in this project yet."
    return {"project": pid, "revision": (head or {}).get("revision"), "first_draft_acceptance": first,
            "repeated_corrections": repeated, "gate_catch_rate": gate, "unrequested_changes": unreq}


async def trend(svc: Any, *, limit: int = 50, offset: int = 0) -> dict[str, Any]:
    """The four numbers for each project, oldest first, for the over-time view."""
    store = svc.store
    total = (await store._one("SELECT COUNT(*) FROM video_projects"))[0]
    rows = await store._all("SELECT id, title, created_at FROM video_projects ORDER BY created_at ASC LIMIT ? OFFSET ?",
                            (int(limit), int(offset)))
    items = []
    for pid, title, created in rows:
        n = await project_numbers(svc, pid)
        items.append({"project": pid, "title": title, "created_at": created,
                      **{k: n[k]["value"] for k in ("first_draft_acceptance", "repeated_corrections",
                                                    "gate_catch_rate", "unrequested_changes")}})
    return {"items": items, "total": int(total), "has_more": offset + len(items) < int(total)}


class GoldenError(ValueError):
    def __init__(self, reason: str, detail: str, status: int = 400) -> None:
        super().__init__(detail)
        self.reason = reason
        self.detail = detail
        self.status = status


def skills_hash(svc: Any) -> str:
    """One hash over the current text of the video skills."""
    h = hashlib.sha256()
    loader = getattr(svc, "_skills", None)
    for name in _SKILLS:
        text = ""
        skill = loader.get_skill(name) if loader is not None and hasattr(loader, "get_skill") else None
        if skill is not None:
            try:
                text = (Path(loader.skills_dir) / skill.path).read_text(encoding="utf-8")
            except OSError:
                text = ""
        else:
            from agntspace.setup.init import _find_defaults_dir

            p = _find_defaults_dir() / "skills" / "creative" / name / "SKILL.md"
            text = p.read_text(encoding="utf-8") if p.is_file() else ""
        h.update(name.encode() + b"\0" + text.encode("utf-8") + b"\0")
    return h.hexdigest()[:12]


class GoldenService:
    def __init__(self, svc: Any) -> None:
        self.svc = svc
        self.store = svc.store

    async def _latest_verified(self, pid: str) -> dict[str, Any] | None:
        row = await self.store._one("SELECT id, revision, created_at FROM video_renders WHERE video_project_id = ? "
                                    "AND status = 'verified' ORDER BY created_at DESC, rowid DESC LIMIT 1", (pid,))
        return {"id": row[0], "revision": row[1], "created_at": row[2]} if row else None

    async def page(self) -> dict[str, Any]:
        briefs = await self.store._all(
            "SELECT b.id, b.video_project_id, b.baseline_render_id, b.note, b.created_at, p.title FROM video_golden_briefs b "
            "LEFT JOIN video_projects p ON p.id = b.video_project_id ORDER BY b.created_at ASC")
        items = []
        for bid, pid, base, note, created, title in briefs:
            pending = await self.store._one(
                "SELECT id FROM video_golden_comparisons WHERE brief_id = ? AND choice IS NULL ORDER BY created_at DESC LIMIT 1",
                (bid,))
            items.append({"id": bid, "project": pid, "title": title, "baseline_render": base, "note": note,
                          "created_at": created, "pending_comparison": pending[0] if pending else None})
        tally: dict[str, dict[str, int]] = {}
        for skills, new_side, choice in await self.store._all(
                "SELECT skills_hash, new_side, choice FROM video_golden_comparisons WHERE choice IS NOT NULL"):
            t = tally.setdefault(skills, {"new": 0, "old": 0, "same": 0})
            t["same" if choice == "same" else ("new" if choice == new_side else "old")] += 1
        return {"items": items, "total": len(items), "has_more": False,  # arch:bounded-by-domain — a hand-picked set of 20 to 50
                "by_skill_revision": [{"skills": k, **v} for k, v in tally.items()], "current_skills": skills_hash(self.svc)}

    async def add(self, pid: str, note: str = "") -> dict[str, Any]:
        if await self.store.get_project(pid) is None:
            raise GoldenError("video_golden_unknown_project", f"No video project {pid!r}.", 404)
        if await self.store._one("SELECT id FROM video_golden_briefs WHERE video_project_id = ?", (pid,)):
            raise GoldenError("video_golden_exists", "This project is already in the golden set.", 409)
        base = await self._latest_verified(pid)
        if base is None:
            raise GoldenError("video_golden_needs_render", "A golden brief needs a verified render as its baseline.", 409)
        bid = f"vg_{secrets.token_hex(5)}"
        await self.store._exec("INSERT INTO video_golden_briefs (id, video_project_id, baseline_render_id, note, created_at) "
                               "VALUES (?, ?, ?, ?, ?)", (bid, pid, base["id"], note[:500], _now()))
        return {"id": bid, "project": pid, "baseline_render": base["id"]}

    async def remove(self, bid: str) -> dict[str, Any]:
        await self.store._exec("DELETE FROM video_golden_comparisons WHERE brief_id = ?", (bid,))
        await self.store._exec("DELETE FROM video_golden_briefs WHERE id = ?", (bid,))
        return {"removed": bid}

    async def compare(self, bid: str) -> dict[str, Any]:
        """A blind pair: the baseline and the newest verified render, sides at
        random. Which side is new is not in the answer."""
        brief = await self.store._one("SELECT video_project_id, baseline_render_id FROM video_golden_briefs WHERE id = ?",
                                      (bid,))
        if brief is None:
            raise GoldenError("video_golden_unknown", f"There is no golden brief {bid!r}.", 404)
        pid, base = brief
        new = await self._latest_verified(pid)
        if new is None or new["id"] == base:
            raise GoldenError("video_golden_no_new_render",
                              "Render this project again (after the skill changed) to compare it with its baseline.", 409)
        new_side = secrets.choice(("left", "right"))
        left, right = (new["id"], base) if new_side == "left" else (base, new["id"])
        cid = f"vgc_{secrets.token_hex(5)}"
        await self.store._exec(
            "INSERT INTO video_golden_comparisons (id, brief_id, left_render_id, right_render_id, new_side, skills_hash, "
            "choice, created_at, decided_at) VALUES (?, ?, ?, ?, ?, ?, NULL, ?, NULL)",
            (cid, bid, left, right, new_side, skills_hash(self.svc), _now()))
        return {"id": cid, "brief": bid, "project": pid,
                "left": f"/api/video/renders/{pid}/{left}/file", "right": f"/api/video/renders/{pid}/{right}/file"}

    async def decide(self, cid: str, choice: str) -> dict[str, Any]:
        if choice not in ("left", "right", "same"):
            raise GoldenError("video_golden_bad_choice", "Pick left, right or same.")
        row = await self.store._one("SELECT new_side, choice FROM video_golden_comparisons WHERE id = ?", (cid,))
        if row is None:
            raise GoldenError("video_golden_unknown", f"There is no comparison {cid!r}.", 404)
        if row[1] is not None:
            raise GoldenError("video_golden_decided", "This comparison was already decided.", 409)
        await self.store._exec("UPDATE video_golden_comparisons SET choice = ?, decided_at = ? WHERE id = ?",
                               (choice, _now(), cid))
        verdict = "same" if choice == "same" else ("new" if choice == row[0] else "old")
        return {"id": cid, "choice": choice, "picked": verdict, "new_side": row[0]}
