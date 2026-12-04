"""Directing the editor (VID1-04 spec): pinned comments, what each is about,
one revision request, and a result for every comment.

* A comment is pinned at a MOMENT (recording time, the player's time) and,
  optionally, a SPOT (shares of the picture). The server works out what it is
  about (:func:`resolve_target`): an effect under the spot, a visual on screen,
  a camera-full passage, the captions, a nearby cut, or the footage itself.
  The person is never asked to classify; they may move the comment to one of
  the other candidates in one click, and that correction reorders which kind
  wins next time in that language (Rule 27).
* **Send to editor** marks the open comments sent and queues one
  ``video_revise`` job. Its handler runs the Video Producer's ``video-revise``
  skill (Rule 17 Tier A). The skill's only write is ``propose_video_revision``
  (:meth:`ReviewService.propose`), which applies the ops as ONE agent
  revision and records a result for EVERY sent comment — a call that leaves
  one out is refused, and an op that changes an existing item must name an
  item one of the comments is about, so "make this smaller" cannot touch
  another visual.

Thresholds and the default order of kinds live in ``edit.yaml review:``.
"""

from __future__ import annotations

import json
import logging
import secrets
from datetime import UTC, datetime
from typing import Any

from agntspace.video.edit_list import NoTranscript
from agntspace.video.edit_ops import EditOpError
from agntspace.video.edit_store import EditConflict
from agntspace.video.edit_times import Span

log = logging.getLogger(__name__)

__all__ = ["ReviewError", "ReviewNotProposed", "ReviewService", "TARGET_KINDS", "ordered_kinds", "resolve_target"]

# arch:deterministic — the closed set of things a comment can be about (engine vocabulary).
TARGET_KINDS = ("effect", "overlay", "layout", "caption", "cut", "footage")
COMMENT_STATUSES = ("open", "sent", "applied", "clarify", "declined")
RESULT_STATUSES = ("applied", "clarify", "declined")
_KIND = "revise"
_PROPOSED_PHASE = "proposed"
# arch:deterministic — which op names touch an existing item, and the field naming it.
_ITEM_OPS = {
    "update_overlay": ("overlay", "overlay_id"), "remove_overlay": ("overlay", "overlay_id"),
    "restore_overlay": ("overlay", "overlay_id"),
    "update_effect": ("effect", "effect_id"), "remove_effect": ("effect", "effect_id"),
    "restore_effect": ("effect", "effect_id"),
    "remove_layout": ("layout", "layout_id"), "restore_layout": ("layout", "layout_id"),
    "restore": ("cut", "cut_id"), "recut": ("cut", "cut_id"), "adjust_cut": ("cut", "cut_id"),
}
# Ops that change the whole video, allowed only when a comment is about that.
_WHOLE_OPS = {"move_passage": "footage", "reset_order": "footage",  # arch:deterministic — op name -> target kind (schema, not policy)
              "set_camera_box": "footage", "set_captions": "caption"}


class ReviewError(ValueError):
    def __init__(self, reason: str, detail: str, status: int = 400) -> None:
        super().__init__(detail)
        self.reason = reason
        self.detail = detail
        self.status = status


class ReviewNotProposed(RuntimeError):
    """The agent finished without calling ``propose_video_revision``."""


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _new_id(prefix: str) -> str:
    return f"{prefix}_{secrets.token_hex(5)}"


# ── the resolver ─────────────────────────────────────────────────────────


def ordered_kinds(precedence: list[str], corrections: list[dict[str, Any]]) -> list[str]:
    """The kinds in the order they win, starting from YAML and moved by the
    person's corrections, oldest first so the latest decides: a kind the
    person moved a comment TO goes just ahead of the kind they moved it FROM.
    ``footage`` (always a candidate) stays last."""
    order = [k for k in precedence if k in TARGET_KINDS and k != "footage"]
    order += [k for k in TARGET_KINDS if k not in order and k != "footage"]
    for row in corrections:
        src, dst = row.get("from_kind"), row.get("to_kind")
        if src not in order or dst not in order or src == dst:
            continue
        if order.index(dst) > order.index(src):
            order.remove(dst)
            order.insert(order.index(src), dst)
    return [*order, "footage"]


def _inside(region: dict[str, Any] | None, x: float | None, y: float | None) -> bool:
    if not region or x is None or y is None:
        return False
    rx, ry, rw, rh = (float(region.get(k, 0)) for k in ("x", "y", "w", "h"))
    return rx <= x <= rx + rw and ry <= y <= ry + rh


def _overlay_rect(ov: dict[str, Any]) -> dict[str, float]:
    tf = ov.get("transform") or {}
    s = float(tf.get("scale", 1.0))
    return {"x": (1 - s) / 2 + float(tf.get("x", 0.0)), "y": (1 - s) / 2 + float(tf.get("y", 0.0)), "w": s, "h": s}


def _holds(item: dict[str, Any], t: int) -> bool:
    a, b = item.get("src_start_ms"), item.get("src_end_ms")
    return a is not None and b is not None and int(a) <= t < int(b)


def _to_output(t: int, order: list[Span]) -> int | None:
    offset = 0
    for span in order:
        if span.start_ms <= t <= span.end_ms:
            return offset + (t - span.start_ms)
        offset += span.length_ms
    return None


def _candidates(state: dict[str, Any], t: int, x: float | None, y: float | None,
                cfg: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    out: dict[str, list[dict[str, Any]]] = {k: [] for k in TARGET_KINDS}
    for ef in state.get("effects") or []:
        if ef.get("status") == "applied" and ef.get("state") in ("on", "hidden_by_layout") and _holds(ef, t) \
                and _inside(ef.get("region"), x, y):
            out["effect"].append({"kind": "effect", "id": ef["id"], "label": str(ef.get("type"))})
    for ov in state.get("overlays") or []:
        if ov.get("status") == "applied" and ov.get("state") == "on" and _holds(ov, t) \
                and (x is None or _inside(_overlay_rect(ov), x, y)):
            out["overlay"].append({"kind": "overlay", "id": ov["id"], "label": str(ov.get("template_title") or ov["template"])})
    for lay in state.get("layouts") or []:
        if lay.get("status") == "applied" and lay.get("state") == "on" and _holds(lay, t):
            out["layout"].append({"kind": "layout", "id": lay["id"], "label": str(lay.get("mode"))})
    captions = ((state.get("document") or {}).get("captions") or {}).get("enabled")
    band = float(cfg.get("caption_band", 0.18))
    if captions and y is not None and y >= 1 - band:
        out["caption"].append({"kind": "caption", "id": None, "label": "captions"})
    order = [Span(int(r["start_ms"]), int(r["end_ms"])) for r in state.get("sequence_ranges") or state.get("kept_ranges") or []]
    near = int(cfg.get("cut_near_ms", 600))
    here = _to_output(t, order)
    if here is not None:
        best: tuple[int, dict[str, Any]] | None = None
        for cut in state.get("cuts") or []:
            if cut.get("status") != "applied" or cut.get("start_ms") is None:
                continue
            # A cut sits where its kept edges meet in the output.
            edge = _to_output(int(cut["start_ms"]), order)
            if edge is None:
                edge = _to_output(int(cut["end_ms"]), order)
            if edge is None:
                continue
            gap = abs(edge - here)
            if gap <= near and (best is None or gap < best[0]):
                best = (gap, {"kind": "cut", "id": cut["id"], "label": str(cut.get("reason") or "cut")})
        if best is not None:
            out["cut"].append(best[1])
    out["footage"].append({"kind": "footage", "id": None, "label": "footage"})
    return out


def resolve_target(state: dict[str, Any], t: int, x: float | None, y: float | None, cfg: dict[str, Any],
                   corrections: list[dict[str, Any]]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """The comment's target and the other candidates, best first."""
    found = _candidates(state, int(t), x, y, cfg)
    ranked: list[dict[str, Any]] = []
    for kind in ordered_kinds(list(cfg.get("precedence") or []), corrections):
        ranked.extend(found.get(kind) or [])
    return ranked[0], ranked[1:]


# ── the service ──────────────────────────────────────────────────────────


_COMMENT_COLS = ("id, video_project_id, revision, time_ms, x, y, body, voice, target_kind, target_id, target_source, "
                 "status, result, result_revision, request_id, created_at, updated_at, taught_skill, taught_note_id")


def _comment_row(r: Any) -> dict[str, Any]:
    keys = [k.strip() for k in _COMMENT_COLS.split(",")]
    row = dict(zip(keys, r, strict=True))
    row["voice"] = bool(row["voice"])
    row["project"] = row.pop("video_project_id")
    return row


class ReviewService:
    def __init__(self, svc: Any) -> None:
        self.svc = svc
        self.store = svc.store
        self.edit = svc.edit_list

    def cfg(self) -> dict[str, Any]:
        block = self.edit.config().get("review")
        return block if isinstance(block, dict) else {}

    # ── reads ─────────────────────────────────────────────────────────

    async def _language(self, pid: str) -> str:
        summary = await self.store.transcript_summary(pid)
        return (summary or {}).get("language") or "und"

    async def target_corrections(self, language: str) -> list[dict[str, Any]]:
        rows = await self.store._all(
            "SELECT from_kind, to_kind, created_at FROM video_target_corrections WHERE language = ? "
            "AND source = 'user_override' ORDER BY created_at ASC, id ASC LIMIT 500", (language,))
        return [{"from_kind": r[0], "to_kind": r[1], "created_at": r[2]} for r in rows]

    async def _comments(self, pid: str, *, status: tuple[str, ...] | None = None) -> list[dict[str, Any]]:
        sql = f"SELECT {_COMMENT_COLS} FROM video_review_comments WHERE video_project_id = ?"
        params: tuple = (pid,)
        if status:
            sql += f" AND status IN ({','.join('?' * len(status))})"
            params += tuple(status)
        rows = await self.store._all(sql + " ORDER BY time_ms ASC, created_at ASC", params)
        return [_comment_row(r) for r in rows]

    async def get_comment(self, pid: str, cid: str) -> dict[str, Any] | None:
        row = await self.store._one(f"SELECT {_COMMENT_COLS} FROM video_review_comments WHERE video_project_id = ? AND id = ?",
                                    (pid, cid))
        return _comment_row(row) if row else None

    async def page(self, pid: str, *, limit: int = 200, offset: int = 0) -> dict[str, Any]:
        """The comments in time order with their candidates, and the latest
        request with its job (one helper for the page, the CLI and the agent)."""
        everything = await self._comments(pid)
        total = len(everything)
        items = everything[offset: offset + limit]
        state = await self.edit.state(pid) if items else None
        corrections = await self.target_corrections(await self._language(pid)) if items else []
        for c in items:
            c["target_label"], c["alternatives"] = self._describe(state, c, corrections)
        req = await self.latest_request(pid)
        return {"items": items, "total": total, "has_more": offset + len(items) < total, "request": req,
                "counts": {s: sum(1 for c in everything if c["status"] == s) for s in COMMENT_STATUSES}}

    def _describe(self, state: dict[str, Any] | None, c: dict[str, Any],
                  corrections: list[dict[str, Any]]) -> tuple[str, list[dict[str, Any]]]:
        if state is None:
            return c["target_kind"], []
        target, others = resolve_target(state, c["time_ms"], c["x"], c["y"], self.cfg(), corrections)
        everything = [target, *others]
        current = next((t for t in everything if t["kind"] == c["target_kind"] and t["id"] == c["target_id"]), None)
        label = current["label"] if current else c["target_kind"]
        return label, [t for t in everything if not (t["kind"] == c["target_kind"] and t["id"] == c["target_id"])]

    async def latest_request(self, pid: str) -> dict[str, Any] | None:
        row = await self.store._one(
            "SELECT id, job_id, base_revision, comment_ids, status, result_revision, created_at FROM video_review_requests "
            "WHERE video_project_id = ? ORDER BY created_at DESC LIMIT 1", (pid,))
        if row is None:
            return None
        job = await self.store.get_job(row[1]) if row[1] else None
        return {"id": row[0], "job": job, "base_revision": row[2], "comment_ids": json.loads(row[3] or "[]"),
                "status": row[4], "result_revision": row[5], "created_at": row[6]}

    # ── the person's writes ───────────────────────────────────────────

    async def add_comment(self, pid: str, *, time_ms: int, x: float | None, y: float | None, body: str,
                          voice: bool = False) -> dict[str, Any]:
        text = (body or "").strip()
        limit = int(self.cfg().get("body_max_chars", 1000))
        if not text:
            raise ReviewError("video_review_empty", "Write or say what should change.")
        if len(text) > limit:
            raise ReviewError("video_review_too_long", f"A comment can be at most {limit} characters.")
        if (x is None) != (y is None) or any(v is not None and not 0 <= v <= 1 for v in (x, y)):
            raise ReviewError("video_review_bad_spot", "A spot needs both x and y between 0 and 1.")
        state = await self.edit.state(pid)
        if not 0 <= int(time_ms) <= int(state["original_ms"]):
            raise ReviewError("video_review_bad_time", f"The moment must be inside the recording (0..{state['original_ms']} ms).")
        corrections = await self.target_corrections(state["language"] or "und")
        target, _ = resolve_target(state, int(time_ms), x, y, self.cfg(), corrections)
        cid = _new_id("rc")
        now = _now()
        await self.store._exec(
            "INSERT INTO video_review_comments (id, video_project_id, revision, time_ms, x, y, body, voice, target_kind, "
            "target_id, target_source, status, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'resolved', "
            "'open', ?, ?)",
            (cid, pid, state["head_revision"], int(time_ms), x, y, text, int(bool(voice)), target["kind"], target["id"], now, now))
        out = await self.get_comment(pid, cid)
        assert out is not None
        out["target_label"], out["alternatives"] = self._describe(state, out, corrections)
        return out

    async def update_comment(self, pid: str, cid: str, *, body: str | None = None, target_kind: str | None = None,
                             target_id: str | None = None) -> dict[str, Any]:
        """Change a comment's words or what it is about. A different target
        is a correction of the resolver (Rule 27); new words on a comment the
        editor answered with a question or a refusal make it open again."""
        c = await self.get_comment(pid, cid)
        if c is None:
            raise ReviewError("video_review_unknown", f"There is no comment {cid!r} on this edit.", 404)
        if c["status"] == "sent":
            raise ReviewError("video_review_busy", "This comment is with the editor; wait for its result.", 409)
        fields: dict[str, Any] = {}
        if body is not None:
            text = body.strip()
            if not text:
                raise ReviewError("video_review_empty", "Write or say what should change.")
            fields["body"] = text[: int(self.cfg().get("body_max_chars", 1000))]
            if c["status"] in ("clarify", "declined"):
                fields["status"] = "open"
        corrected = False
        if target_kind is not None:
            if target_kind not in TARGET_KINDS:
                raise ReviewError("video_review_bad_target", f"A comment is about one of {', '.join(TARGET_KINDS)}.")
            state = await self.edit.state(pid)
            target, others = resolve_target(state, c["time_ms"], c["x"], c["y"], self.cfg(), [])
            allowed = {(t["kind"], t["id"]) for t in [target, *others]}
            if (target_kind, target_id) not in allowed:
                raise ReviewError("video_review_bad_target", "That is not on screen at this comment's moment and spot.")
            if (target_kind, target_id) != (c["target_kind"], c["target_id"]):
                fields.update(target_kind=target_kind, target_id=target_id, target_source="person")
                corrected = target_kind != c["target_kind"]
        if not fields:
            return c
        fields["updated_at"] = _now()
        sets = ", ".join(f"{k} = ?" for k in fields)
        await self.store._exec(f"UPDATE video_review_comments SET {sets} WHERE video_project_id = ? AND id = ?",
                               (*fields.values(), pid, cid))
        if corrected:
            await self.store._exec(
                "INSERT INTO video_target_corrections (video_project_id, language, from_kind, to_kind, source, created_at) "
                "VALUES (?, ?, ?, ?, 'user_override', ?)", (pid, await self._language(pid), c["target_kind"], target_kind, _now()))
        out = await self.get_comment(pid, cid)
        assert out is not None
        out["target_corrected"] = corrected
        return out

    def producer(self, target_kind: str) -> str:
        """The skill that produced this kind of target (VID1-05), from YAML."""
        return str((self.cfg().get("producers") or {}).get(target_kind) or "")

    async def teach(self, pid: str, cid: str, *, notes: Any, note: str | None = None) -> dict[str, Any]:
        """Turn a comment into a note for the skill that produced its target.
        The note waits in that skill's notes until the person drafts and
        approves a revision of the skill (the reviewed skill-revision path)."""
        c = await self.get_comment(pid, cid)
        if c is None:
            raise ReviewError("video_review_unknown", f"There is no comment {cid!r} on this edit.", 404)
        if c.get("taught_note_id"):
            raise ReviewError("video_review_already_taught",
                              f"This comment was already taught to {c.get('taught_skill')}.", 409)
        skill = self.producer(c["target_kind"])
        if not skill:
            raise ReviewError("video_review_no_producer",
                              f"No skill is named as the producer of a {c['target_kind']} in the video-edit YAML.", 409)
        if notes is None:
            raise ReviewError("video_review_notes_unavailable", "Skill notes are not running in this deployment.", 503)
        text = (note or "").strip() or c["body"].strip()
        if c.get("result"):
            text = f"{text}\n(Editor's result: {c['result']})"
        added = await notes.add(skill, text[:2000], source="user")
        note_id = int(added["id"])
        await self.store._exec("UPDATE video_review_comments SET taught_skill = ?, taught_note_id = ? "
                               "WHERE video_project_id = ? AND id = ?", (skill, int(note_id), pid, cid))
        return {"comment": cid, "skill": skill, "note_id": int(note_id), "target_kind": c["target_kind"]}

    async def delete_comment(self, pid: str, cid: str) -> None:
        c = await self.get_comment(pid, cid)
        if c is None:
            raise ReviewError("video_review_unknown", f"There is no comment {cid!r} on this edit.", 404)
        if c["status"] == "sent":
            raise ReviewError("video_review_busy", "This comment is with the editor; wait for its result.", 409)
        await self.store._exec("DELETE FROM video_review_comments WHERE video_project_id = ? AND id = ?", (pid, cid))

    async def send(self, pid: str) -> dict[str, Any]:
        """The open comments as one request to the editor."""
        if await self.store.transcript_summary(pid) is None:
            raise NoTranscript(pid)
        active = await self.store.active_job(pid, kind=_KIND)
        if active is not None:
            raise ReviewError("video_review_busy", "The editor is still working on the last request.", 409)
        open_ = await self._comments(pid, status=("open",))
        if not open_:
            raise ReviewError("video_review_nothing_to_send", "There are no open comments to send.", 409)
        cap = int(self.cfg().get("max_comments_per_request", 30))
        chosen = open_[:cap]
        state = await self.edit.state(pid)
        job = await self.store.create_job(pid, kind=_KIND)
        rid = _new_id("rr")
        now = _now()
        await self.store._exec(
            "INSERT INTO video_review_requests (id, video_project_id, job_id, base_revision, comment_ids, status, "
            "created_at, updated_at) VALUES (?, ?, ?, ?, ?, 'queued', ?, ?)",
            (rid, pid, job["id"], state["head_revision"], json.dumps([c["id"] for c in chosen]), now, now))
        for c in chosen:
            await self.store._exec("UPDATE video_review_comments SET status = 'sent', request_id = ?, updated_at = ? "
                                   "WHERE id = ?", (rid, now, c["id"]))
        queue = getattr(self.svc, "_work_queue", None)
        if queue is not None:
            wq_id = await queue.enqueue("video_revise", {"job_id": job["id"]}, deduplicate=False)
            await self.store.update_job(job["id"], work_queue_id=wq_id)
        return {"request": await self.latest_request(pid), "sent": len(chosen), "left_open": len(open_) - len(chosen)}

    # ── the job ───────────────────────────────────────────────────────

    async def _request_for_job(self, job_id: str) -> dict[str, Any] | None:
        row = await self.store._one("SELECT id, video_project_id FROM video_review_requests WHERE job_id = ?", (job_id,))
        return {"id": row[0], "project": row[1]} if row else None

    async def skill_args(self, pid: str, request_id: str) -> dict[str, Any]:
        state = await self.edit.state(pid)
        words = await self.store.all_words(pid)
        req = await self.latest_request(pid)
        ids = set((req or {}).get("comment_ids") or [])
        comments = [c for c in await self._comments(pid) if c["id"] in ids]
        return {
            "project": pid, "request": request_id, "language": state["language"] or "und",
            "head_revision": state["head_revision"], "word_count": state["word_count"],
            "hand_edits": state.get("hand_edits") or {},
            "comments": [{"comment_id": c["id"], "text": c["body"], "spoken": c["voice"], "time_ms": c["time_ms"],
                          "spot": None if c["x"] is None else {"x": c["x"], "y": c["y"]},
                          "about": {"kind": c["target_kind"], "id": c["target_id"]},
                          "target": self._source(state, words, c)} for c in comments],
        }

    def _source(self, state: dict[str, Any], words: list[dict[str, Any]], c: dict[str, Any]) -> dict[str, Any]:
        """What the comment is about, as the agent needs it to act."""
        kind, tid = c["target_kind"], c["target_id"]
        lists = {"overlay": "overlays", "effect": "effects", "layout": "layouts", "cut": "cuts"}
        if kind in lists:
            item = next((i for i in state.get(lists[kind]) or [] if i.get("id") == tid), None)
            if item is not None:
                keep = ("id", "template", "params", "start_word", "end_word", "lead_ms", "hold_ms", "transform", "type",
                        "region", "mode", "after_word", "before_word", "reason", "reasons", "words", "status", "author")
                return {k: item[k] for k in keep if k in item}
        spoken = [w for w in words if int(w["start_ms"]) <= c["time_ms"] + 1500 and int(w["end_ms"]) >= c["time_ms"] - 1500]
        return {"words_here": " ".join(str(w.get("text") or "").strip() for w in spoken),
                "word_index": spoken[0]["idx"] if spoken else None,
                "captions": (state.get("document") or {}).get("captions")}

    async def run(self, job_id: str, *, agent: Any) -> dict[str, Any]:
        job = await self.store.get_job(job_id)
        if job is None:
            return {"ok": False, "reason": "job_missing"}
        if job["status"] in ("completed", "cancelled"):
            return {"ok": True, "status": job["status"], "skipped": True}
        req = await self._request_for_job(job_id)
        if req is None:
            await self._fail(job_id, "The request for this job is missing.")
            return {"ok": False, "reason": "request_missing"}
        pid = req["project"]
        if job["cancel_requested"]:
            await self._release(req["id"])
            await self.store.update_job(job_id, status="cancelled")
            return {"ok": True, "status": "cancelled"}
        await self.store.update_job(job_id, status="running", phase="agent", progress=0.2, error_reason=None,
                                    error_detail=None)
        await self.store._exec("UPDATE video_review_requests SET status = 'running', updated_at = ? WHERE id = ?",
                               (_now(), req["id"]))
        if agent is None:
            await self._fail(job_id, "No agent is available in this process to revise the edit.")
            raise ReviewNotProposed("no agent available")
        try:
            args = await self.skill_args(pid, req["id"])
            await agent.invoke_skill("video-revise", args, agent_name="video-producer", caller="video_revise")
        except Exception as exc:
            await self._fail(job_id, f"The editor could not work on the comments: {type(exc).__name__}: {exc}"[:2000])
            raise
        after = await self.store.get_job(job_id)
        if not after or after.get("phase") != _PROPOSED_PHASE:
            await self._fail(job_id, "The editor finished without answering the comments "
                                     "(it never called propose_video_revision).")
            raise ReviewNotProposed(job_id)
        await self.store.update_job(job_id, status="completed", progress=1.0, error_reason=None, error_detail=None)
        self.svc._emit("system", "video_revision_applied", "The editor answered the comments on a recording",
                       {"project": pid, "request": req["id"]})
        return {"ok": True, "status": "completed"}

    async def _release(self, request_id: str) -> None:
        """A request that will not run gives its comments back to the person."""
        await self.store._exec("UPDATE video_review_comments SET status = 'open', request_id = NULL, updated_at = ? "
                               "WHERE request_id = ? AND status = 'sent'", (_now(), request_id))
        await self.store._exec("UPDATE video_review_requests SET status = 'cancelled', updated_at = ? WHERE id = ?",
                               (_now(), request_id))

    async def _fail(self, job_id: str, detail: str) -> None:
        await self.store.update_job(job_id, status="failed", error_reason="video_revise_failed", error_detail=detail)

    # ── the agent tool ────────────────────────────────────────────────

    async def propose(self, pid: str, *, request_id: str, base_revision: int | None, ops: list[Any],
                      results: list[Any], agent_key: str | None = "video-producer") -> dict[str, Any]:
        """Apply the editor's ops as one revision and record a result for every
        sent comment. Refused as a whole (with the reason) when a comment has
        no result, a result names a comment that was not sent, or an op
        changes an item no comment is about."""
        row = await self.store._one(
            "SELECT comment_ids, status, job_id FROM video_review_requests WHERE id = ? AND video_project_id = ?",
            (request_id, pid))
        if row is None:
            raise ReviewError("video_review_unknown_request", f"There is no request {request_id!r} on this edit.", 404)
        if row[1] not in ("queued", "running"):
            raise ReviewError("video_review_request_closed", f"Request {request_id} is already {row[1]}.", 409)
        ids = list(json.loads(row[0] or "[]"))
        sent = {c["id"]: c for c in await self._comments(pid) if c["id"] in ids}
        by_comment: dict[str, dict[str, Any]] = {}
        for raw in results if isinstance(results, list) else []:
            r = raw if isinstance(raw, dict) else {}
            cid = str(r.get("comment_id") or "")
            status = r.get("status")
            summary = str(r.get("summary") or "").strip()
            if cid not in sent:
                raise ReviewError("video_review_bad_result", f"Comment {cid!r} was not part of this request.")
            if status not in RESULT_STATUSES:
                raise ReviewError("video_review_bad_result", f"A result's status is one of {', '.join(RESULT_STATUSES)}.")
            if not summary:
                raise ReviewError("video_review_bad_result", f"The result for {cid} needs a one-line summary the person reads.")
            by_comment[cid] = {"status": status, "summary": summary[:500]}
        missing = [cid for cid in ids if cid not in by_comment]
        if missing:
            raise ReviewError("video_review_missing_result", f"Every comment needs a result; missing: {', '.join(missing)}.")
        ops = ops if isinstance(ops, list) else []
        if ops and not any(r["status"] == "applied" for r in by_comment.values()):
            raise ReviewError("video_review_bad_result", "Changes were sent but no comment is marked applied.")
        if any(r["status"] == "applied" for r in by_comment.values()) and not ops:
            raise ReviewError("video_review_bad_result", "A comment is marked applied but no change was sent.")
        targets = {(c["target_kind"], c["target_id"]) for c in sent.values()}
        kinds = {c["target_kind"] for c in sent.values()}
        for op in ops:
            name = op.get("op") if isinstance(op, dict) else None
            if name in _ITEM_OPS:
                kind, field = _ITEM_OPS[name]
                if (kind, op.get(field)) not in targets:
                    raise ReviewError("video_review_off_target",
                                      f"{name} on {op.get(field)!r} changes something no comment is about; "
                                      "only the items the comments point at may change.")
            elif name in _WHOLE_OPS and _WHOLE_OPS[name] not in kinds:
                raise ReviewError("video_review_off_target", f"{name} changes the whole video, and no comment asks for that.")
        revision = None
        if ops:
            try:
                state = await self.edit.apply(pid, base_revision=base_revision, ops=ops, author="agent",
                                              agent_key=agent_key, summary=f"Answered {len(ids)} comment(s)")
            except EditOpError as exc:
                raise ReviewError(exc.reason, exc.detail) from None
            except EditConflict as exc:
                raise ReviewError("video_edit_conflict", f"The edit changed; the head is now {exc.head}.", 409) from None
            revision = state["head_revision"]
        now = _now()
        for cid, r in by_comment.items():
            await self.store._exec(
                "UPDATE video_review_comments SET status = ?, result = ?, result_revision = ?, updated_at = ? WHERE id = ?",
                (r["status"], r["summary"], revision if r["status"] == "applied" else None, now, cid))
        await self.store._exec("UPDATE video_review_requests SET status = 'answered', result_revision = ?, updated_at = ? "
                               "WHERE id = ?", (revision, now, request_id))
        if row[2]:
            await self.store.update_job(row[2], phase=_PROPOSED_PHASE, progress=0.9)
        return {"ok": True, "revision": revision,
                "results": [{"comment_id": cid, **r} for cid, r in by_comment.items()]}
