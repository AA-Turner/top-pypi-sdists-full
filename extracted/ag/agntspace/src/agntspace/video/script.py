"""Script stage (VID1-12): outline and script in the person's voice from their
own notes, with visual beats; the recording's transcript is aligned to the
script; title, description and chapters come from it.

* **Drafting** is a ``video_script_draft`` job: the agent runs the
  ``video-script`` skill (Tier A) with the person's notes, samples of how
  they speak (their earlier transcripts) and the edits they made to earlier
  scripts, and answers through ``propose_video_script``. The word budget
  uses the same style presets as the Videos module's scene writer
  (``video/adapters.py``), so a 60-second script means the same in both.
* **Versions.** Every proposal and every hand edit is a new version. A hand
  edit of an agent version is a correction the next draft reads back
  (Rule 27): the beats before and after.
* **Alignment** is deterministic: the script's words and the transcript's
  words are matched in order (``difflib``), and each beat gets the
  transcript words it was said in, or ``said: false``. Nothing is guessed.
* **Title, description and chapters** come from the latest version and the
  alignment; a chapter is an outline section whose first beat was said.
"""

from __future__ import annotations

import difflib
import json
import re
import secrets
from datetime import UTC, datetime
from typing import Any

__all__ = ["ScriptError", "ScriptService", "align"]

_JOB = "script_draft"
_WORD = re.compile(r"\w+", re.UNICODE)  # arch:deterministic — Unicode-aware tokenizer, not a content pattern
_COLS = "id, video_project_id, version, title, description, outline_json, beats_json, sources_json, author, created_at"


class ScriptError(ValueError):
    def __init__(self, reason: str, detail: str, status: int = 400) -> None:
        super().__init__(detail)
        self.reason = reason
        self.detail = detail
        self.status = status


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _tokens(text: str) -> list[str]:
    return [w.casefold() for w in _WORD.findall(text or "")]


def _row(r: Any) -> dict[str, Any]:
    keys = [k.strip() for k in _COLS.split(",")]
    out = dict(zip(keys, r, strict=True))
    out["project"] = out.pop("video_project_id")
    for k in ("outline", "beats", "sources"):
        out[k] = json.loads(out.pop(f"{k}_json") or "[]")
    return out


def align(beats: list[dict[str, Any]], words: list[dict[str, Any]], *, min_share: float) -> list[dict[str, Any]]:
    """Each beat with the transcript words it was said in. A beat counts as
    said when at least ``min_share`` of its words matched in order."""
    script: list[tuple[int, str]] = [(i, t) for i, b in enumerate(beats) for t in _tokens(b.get("narration", ""))]
    spoken = [_tokens(w["text"]) for w in words]
    flat: list[tuple[int, str]] = [(wi, t) for wi, ts in enumerate(spoken) for t in ts]
    matcher = difflib.SequenceMatcher(a=[t for _i, t in script], b=[t for _w, t in flat], autojunk=False)
    hits: dict[int, list[int]] = {}
    for block in matcher.get_matching_blocks():
        for k in range(block.size):
            beat = script[block.a + k][0]
            hits.setdefault(beat, []).append(flat[block.b + k][0])
    out = []
    for i, b in enumerate(beats):
        n = len(_tokens(b.get("narration", "")))
        got = hits.get(i, [])
        share = len(got) / n if n else 0.0
        said = bool(got) and share >= min_share
        entry = {**b, "index": i, "said": said, "match": round(share, 2)}
        if said:
            first, last = min(got), max(got)
            entry.update({"start_word": first, "end_word": last, "start_ms": int(words[first]["start_ms"]),
                          "end_ms": int(words[last]["end_ms"])})
        out.append(entry)
    return out


class ScriptService:
    def __init__(self, svc: Any) -> None:
        self.svc = svc
        self.store = svc.store

    def cfg(self) -> dict[str, Any]:
        block = self.svc.edit_list.config().get("script")
        return block if isinstance(block, dict) else {}

    # ---- versions ----------------------------------------------------------

    async def latest(self, pid: str) -> dict[str, Any] | None:
        r = await self.store._one(f"SELECT {_COLS} FROM video_scripts WHERE video_project_id = ? "  # noqa: S608
                                  "ORDER BY version DESC LIMIT 1", (pid,))
        return _row(r) if r else None

    async def versions(self, pid: str) -> list[dict[str, Any]]:
        rows = await self.store._all(f"SELECT {_COLS} FROM video_scripts WHERE video_project_id = ? "  # noqa: S608
                                     "ORDER BY version ASC", (pid,))
        return [_row(r) for r in rows]

    def _validate(self, title: Any, description: Any, outline: Any, beats: Any) -> tuple[str, str, list, list]:
        cfg = self.cfg()
        if not isinstance(beats, list) or not beats:
            raise ScriptError("video_script_no_beats", "A script needs at least one beat with narration.")
        clean = []
        for i, b in enumerate(beats[: int(cfg.get("max_beats") or 80)]):
            if not isinstance(b, dict) or not str(b.get("narration") or "").strip():
                raise ScriptError("video_script_bad_beat", f"Beat {i + 1} has no narration.")
            clean.append({"section": str(b.get("section") or "")[:120], "narration": str(b["narration"]).strip()[:2000],
                          "visual": str(b.get("visual") or "").strip()[:500]})
        sections = [str(s).strip()[:120] for s in (outline if isinstance(outline, list) else []) if str(s).strip()]
        return str(title or "").strip()[:150], str(description or "").strip()[:2000], sections, clean

    async def save(self, pid: str, *, title: Any, description: Any, outline: Any, beats: Any, author: str,
                   sources: list[str] | None = None) -> dict[str, Any]:
        if await self.store.get_project(pid) is None:
            raise ScriptError("video_script_unknown_project", f"No video project {pid!r}.", 404)
        title, description, outline, beats = self._validate(title, description, outline, beats)
        prev = await self.latest(pid)
        version = (prev["version"] + 1) if prev else 1
        sid = f"vs_{secrets.token_hex(5)}"
        await self.store._exec(
            f"INSERT INTO video_scripts ({_COLS}) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",  # noqa: S608
            (sid, pid, version, title, description, json.dumps(outline, ensure_ascii=False),
             json.dumps(beats, ensure_ascii=False), json.dumps(sources if sources is not None else (prev or {}).get("sources") or []),
             author, _now()))
        out = await self.latest(pid)
        assert out is not None
        out["corrected"] = bool(prev and prev["author"] == "agent" and author == "user")
        return out

    async def corrections(self, *, limit: int) -> list[dict[str, Any]]:
        """The person's edits of agent scripts, newest first: the beats before
        and after (Rule 27; never the agent's own versions alone)."""
        rows = await self.store._all(f"SELECT {_COLS} FROM video_scripts ORDER BY video_project_id, version", ())
        by_pid: dict[str, list[dict[str, Any]]] = {}
        for r in rows:
            item = _row(r)
            by_pid.setdefault(item["project"], []).append(item)
        out = []
        for items in by_pid.values():
            for before, after in zip(items, items[1:], strict=False):
                if before["author"] == "agent" and after["author"] == "user":
                    changed = [{"before": a, "after": b} for a, b in zip(before["beats"], after["beats"], strict=False)
                               if a != b][:4]
                    if changed:
                        out.append({"created_at": after["created_at"], "changes": changed,
                                    "title": {"before": before["title"], "after": after["title"]}})
        out.sort(key=lambda c: c["created_at"], reverse=True)
        return out[:limit]

    # ---- drafting ------------------------------------------------------------

    async def request(self, pid: str, *, sources: list[str], brief: str, target_seconds: int) -> dict[str, Any]:
        if await self.store.get_project(pid) is None:
            raise ScriptError("video_script_unknown_project", f"No video project {pid!r}.", 404)
        clean = [s for s in sources if isinstance(s, str) and s.split("/", 1)[0] in self._readable_roots()]
        if not clean and not brief.strip():
            raise ScriptError("video_script_no_material", "Pick at least one note, or describe the video.")
        active = await self.store.active_job(pid, kind=_JOB)
        if active is not None:
            return active
        job = await self.store.create_job(pid, kind=_JOB)
        queue = getattr(self.svc, "_work_queue", None)
        if queue is not None:
            wq_id = await queue.enqueue("video_script_draft", {"job_id": job["id"], "sources": clean,
                                                               "brief": brief[:2000], "target_seconds": int(target_seconds)},
                                        deduplicate=False)
            await self.store.update_job(job["id"], work_queue_id=wq_id)
        return await self.store.get_job(job["id"])  # type: ignore[return-value]

    def _readable_roots(self) -> tuple[str, ...]:
        return tuple(self.cfg().get("source_roots") or ("knowledge", "journal", "projects"))

    async def skill_args(self, pid: str, *, sources: list[str], brief: str, target_seconds: int) -> dict[str, Any]:
        import asyncio

        from agntspace.projects.workspace import resolve_logical
        from agntspace.video.adapters import _load_style_config

        cfg = self.cfg()
        per_note = int(cfg.get("max_chars_per_note") or 8000)
        notes = []
        for logical in sources[: int(cfg.get("max_notes") or 6)]:
            try:
                path = resolve_logical(self.svc._paths, logical)
                text = await asyncio.to_thread(path.read_text, encoding="utf-8")
            except (OSError, UnicodeError, ValueError):
                continue
            notes.append({"path": logical, "text": text[:per_note]})
        voice = []
        rows = await self.store._all("SELECT id FROM video_projects WHERE id != ? ORDER BY created_at DESC LIMIT 5", (pid,))
        for (other,) in rows:
            words = await self.store.all_words(other)
            if words:
                voice.append(" ".join(w["text"] for w in words)[: int(cfg.get("voice_sample_chars") or 1500)])
            if len(voice) >= int(cfg.get("voice_samples") or 3):
                break
        style = _load_style_config(getattr(self.svc, "_skills", None))
        preset = (style.get("presets") or {}).get(str(cfg.get("style_preset") or "explainer"), {})
        spw = float(preset.get("seconds_per_word_min", 0.30))
        project = await self.store.get_project(pid)
        summary = await self.store.transcript_summary(pid)
        return {
            "project": pid, "title": (project or {}).get("title") or "", "brief": brief,
            "language": (summary or {}).get("language") or str(cfg.get("default_language") or ""),
            "target_seconds": int(target_seconds), "target_words": int(max(20, target_seconds / max(spw, 0.1) * 0.85)),
            "notes": notes, "voice_samples": voice,
            "your_edits": await self.corrections(limit=int(cfg.get("max_correction_examples") or 6)),
            "max_beats": int(cfg.get("max_beats") or 80),
        }

    async def run(self, job_id: str, *, agent: Any, sources: list[str], brief: str, target_seconds: int) -> dict[str, Any]:
        job = await self.store.get_job(job_id)
        if job is None:
            return {"ok": False, "reason": "job_missing"}
        if job["status"] in ("completed", "cancelled"):
            return {"ok": True, "status": job["status"], "skipped": True}
        pid = job["video_project_id"]
        before = await self.latest(pid)
        await self.store.update_job(job_id, status="running", phase="script", progress=0.1)
        args = await self.skill_args(pid, sources=sources, brief=brief, target_seconds=target_seconds)
        try:
            await agent.invoke_skill("video-script", args, agent_name="video-producer", caller="video_script_draft")
        except Exception as exc:
            await self.store.update_job(job_id, status="failed", error_reason="video_script_draft_failed",
                                        error_detail=f"{type(exc).__name__}: {exc}"[:2000])
            raise
        after = await self.latest(pid)
        if after is None or (before is not None and after["version"] == before["version"]):
            await self.store.update_job(job_id, status="failed", error_reason="video_script_draft_failed",
                                        error_detail="The agent finished without proposing a script.")
            raise RuntimeError("The agent finished without proposing a script; the draft is retried.")
        await self.store.update_job(job_id, status="completed", phase=None, progress=1.0)
        return {"ok": True, "version": after["version"]}

    # ---- the recording against the script --------------------------------------

    async def view(self, pid: str) -> dict[str, Any]:
        script = await self.latest(pid)
        if script is None:
            return {"script": None, "aligned": None, "metadata": None}
        words = await self.store.all_words(pid)
        aligned = align(script["beats"], words, min_share=float(self.cfg().get("min_said_share") or 0.6)) if words else None
        chapters = []
        if aligned:
            seen: set[str] = set()
            for b in aligned:
                if b["section"] and b["section"] not in seen and b["said"]:
                    seen.add(b["section"])
                    chapters.append({"at_ms": b["start_ms"], "title": b["section"]})
            if chapters and chapters[0]["at_ms"] > 0:
                chapters[0]["at_ms"] = 0
        said = sum(1 for b in aligned or [] if b["said"])
        return {"script": script, "aligned": aligned,
                "coverage": {"said": said, "beats": len(script["beats"])} if aligned is not None else None,
                "metadata": {"title": script["title"], "description": script["description"], "chapters": chapters}}
