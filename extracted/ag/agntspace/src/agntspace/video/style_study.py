"""Style study (VID1-09): turn a video the person likes into style notes for
the visuals skill, reviewed before they are used.

* The person imports the video as a video project (the same import and
  transcript as their own recordings) and asks for a study.
* A ``video_style_study`` job samples frames across the whole recording and
  takes the transcript, then a vision model writes notes about patterns,
  layout, type, colour and rhythm. The instruction and the limits live in
  the ``style_study`` YAML block (Rule 12); the instruction forbids copying
  the other creator's assets, text or logos, and asks for nothing the frames
  do not show (Rule 16).
* The notes come back as a ``video-style-study`` proposal. Nothing joins the
  skill until the person approves; approval adds the notes, with one frame,
  to the visuals skill's references through the shared reference library.
  Rejection discards them.
* Which vision model may see the frames follows the YAML's ``vision_policy``
  (``cloud``, ``local`` or ``text_only``), checked before every call, and
  the cost budget is checked too. A failed or empty answer raises, so the
  work queue retries (Rule 10); no vision model is a failure with a reason.
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
import logging
from typing import Any

from agntspace.automation.capability_proposals import get_proposal, reject_proposal, write_proposal

log = logging.getLogger(__name__)

__all__ = ["KIND", "StyleStudyError", "StyleStudyService", "approve_style_study_proposal", "reject_style_study_proposal"]

KIND = "video-style-study"
_JOB = "style_study"


class StyleStudyError(RuntimeError):
    def __init__(self, reason: str, detail: str) -> None:
        super().__init__(detail)
        self.reason = reason
        self.detail = detail


class StyleStudyService:
    def __init__(self, svc: Any) -> None:
        self.svc = svc
        self.store = svc.store

    def cfg(self) -> dict[str, Any]:
        block = self.svc.edit_list.config().get("style_study")
        return block if isinstance(block, dict) else {}

    async def request(self, pid: str) -> dict[str, Any]:
        from agntspace.video.edit_list import NoTranscript

        if await self.store.transcript_summary(pid) is None:
            raise NoTranscript(pid)
        active = await self.store.active_job(pid, kind=_JOB)
        if active is not None:
            return active
        job = await self.store.create_job(pid, kind=_JOB)
        queue = getattr(self.svc, "_work_queue", None)
        if queue is not None:
            wq_id = await queue.enqueue("video_style_study", {"job_id": job["id"]}, deduplicate=False)
            await self.store.update_job(job["id"], work_queue_id=wq_id)
        return await self.store.get_job(job["id"])  # type: ignore[return-value]

    async def latest(self, pid: str) -> dict[str, Any] | None:
        return await self.store.latest_job(pid, kind=_JOB)

    async def run(self, job_id: str, *, llm: Any, model_router: Any, cost_tracker: Any, vault_dir: Any) -> dict[str, Any]:
        job = await self.store.get_job(job_id)
        if job is None:
            return {"ok": False, "reason": "job_missing"}
        if job["status"] in ("completed", "cancelled"):
            return {"ok": True, "status": job["status"], "skipped": True}
        pid = job["video_project_id"]
        await self.store.update_job(job_id, status="running", phase="study", progress=0.1)
        try:
            out = await self._run(job_id, pid, llm=llm, model_router=model_router, cost_tracker=cost_tracker,
                                  vault_dir=vault_dir)
        except StyleStudyError as exc:
            # A missing vision model or an exhausted budget is not fixed by
            # retrying: it fails with its reason and remedy (Rule 26).
            await self.store.update_job(job_id, status="failed", error_reason=exc.reason, error_detail=exc.detail[:2000])
            self.svc._emit("system", "video_style_study_failed", "A style study could not run",
                           {"project": pid, "reason": exc.reason})
            return {"ok": False, "reason": exc.reason}
        except Exception as exc:
            await self.store.update_job(job_id, status="failed", error_reason="video_style_study_failed",
                                        error_detail=f"{type(exc).__name__}: {exc}"[:2000])
            raise
        await self.store.update_job(job_id, status="completed", phase=None, progress=1.0)
        self.svc._emit("agent", "video_style_study_proposed", "Proposed style notes from a video you like",
                       {"project": pid, "proposal": out.get("proposal")})
        return {"ok": True, **out}

    async def _run(self, job_id: str, pid: str, *, llm: Any, model_router: Any, cost_tracker: Any,
                   vault_dir: Any) -> dict[str, Any]:
        from agntspace.infra.ffmpeg import resolve
        from agntspace.integrations.browser_vision import resolve_browser_vision_model
        from agntspace.llm.base import ImageContent
        from agntspace.video.privacy import _frame_png, _sample_times

        cfg = self.cfg()
        prompt = str(cfg.get("prompt") or "").strip()
        if not prompt:
            raise StyleStudyError("video_style_study_no_prompt", "The style_study block of the video-edit skill has no prompt.")
        model, reason = resolve_browser_vision_model(model_router, str(cfg.get("vision_policy") or "cloud"))
        if model is None or llm is None:
            raise StyleStudyError("video_style_study_no_vision",
                                  f"No vision model may read these frames ({reason or 'no provider'}).")
        if cost_tracker is not None:
            try:
                await cost_tracker.check_budget_or_raise()
            except Exception as exc:
                if "Budget" in type(exc).__name__:
                    raise StyleStudyError("video_style_study_budget", str(exc)) from exc
                log.debug("budget gate errored before a style study; continuing", exc_info=True)
        status = resolve()
        if not status.get("ok"):
            raise RuntimeError(f"FFmpeg is not usable: {status.get('reason')}")
        ff = str(status["ffmpeg"])
        project = await self.store.get_project(pid)
        role = "screen" if (project or {}).get("layout") == "two_files" else "combined"
        source = await self.store.get_source(pid, role)
        if source is None or project is None:
            raise RuntimeError(f"The {role} recording is missing.")
        path = self.svc.source_path(source)
        state = await self.svc.edit_list.state(pid)
        span = [{"start_ms": 0, "end_ms": int(state["original_ms"])}]
        times = _sample_times(span, int(cfg.get("step_ms") or 5000), int(cfg.get("max_frames") or 8))
        frames: list[tuple[int, bytes]] = []
        for t in times[: int(cfg.get("max_frames") or 8)]:
            png = await asyncio.to_thread(_frame_png, ff, path, t)
            if png:
                frames.append((t, png))
        if not frames:
            raise RuntimeError("No frame could be read from the recording.")
        words = await self.store.all_words(pid)
        transcript = " ".join(w["text"] for w in words)[: int(cfg.get("max_transcript_chars") or 6000)]
        await self.store.update_job(job_id, progress=0.4)
        images = [ImageContent(base64_data=base64.b64encode(b).decode("ascii"), media_type="image/png") for _t, b in frames]
        resp = await llm.complete_vision(prompt=f"{prompt}\n\nTranscript:\n{transcript}", images=images,
                                         max_tokens=int(cfg.get("max_tokens") or 4000), temperature=0.2, model=model)
        notes = str(getattr(resp, "content", "") or "").strip()
        if len(notes) < int(cfg.get("min_chars") or 200):
            raise RuntimeError("The vision model returned no usable notes; the study is retried.")
        kept = frames[: int(cfg.get("frames_kept") or 3)]
        logicals = []
        for i, (t, png) in enumerate(kept):
            logicals.append(await self._save_frame(project, job_id, i, png, t))
        digest = hashlib.sha256(notes.encode("utf-8")).hexdigest()[:10]
        proposal, err = write_proposal(
            vault_dir, KIND, target=f"{pid}:{digest}", title=f"Style notes from {project['title']}",
            description=notes[:600], rationale="You asked for a study of this video's style. The notes join the "
                                               "visuals skill only if you approve them.",
            payload={"project": pid, "title": project["title"], "notes": notes, "frames": logicals, "model": str(model)},
        )
        if proposal is None:
            raise RuntimeError(f"The style notes could not be saved for review: {err}")
        return {"proposal": proposal.proposal_id, "frames": len(frames), "model": str(model)}

    async def _save_frame(self, project: dict[str, Any], job_id: str, i: int, png: bytes, t_ms: int) -> str:
        logical = f"projects/{project['project']}/downloads/video/style-study/{job_id}/frame-{i}-{t_ms}.png"
        writer = self.svc._writer
        if writer is not None:
            await writer.awrite_bytes(logical, png, trust_reason="video_style_study")
        else:
            from agntspace.projects.workspace import resolve_logical

            target = resolve_logical(self.svc._paths, logical)
            await asyncio.to_thread(target.parent.mkdir, parents=True, exist_ok=True)
            await asyncio.to_thread(target.write_bytes, png)
        return logical


async def approve_style_study_proposal(vault_dir: Any, proposal_id: str, *, loader: Any, writer: Any,
                                       paths: Any, skill: str) -> tuple[bool, str, dict]:
    """Add the reviewed notes (and one frame) to ``skill``'s references."""
    proposal = get_proposal(vault_dir, KIND, proposal_id)
    if proposal is None:
        return False, "proposal_not_found", {}
    if loader is None or writer is None:
        return False, "skills_unavailable", {}
    from agntspace.skills.reference_library import ReferenceLibraryError, add_reference
    from agntspace.vault.reader import dump_frontmatter

    p = proposal.payload or {}
    notes = str(p.get("notes") or "")
    if not notes:
        return False, "proposal_missing_notes", {}
    image = b""
    for logical in p.get("frames") or []:
        from agntspace.projects.workspace import resolve_logical

        f = resolve_logical(paths, logical)
        if f.is_file():
            image = await asyncio.to_thread(f.read_bytes)
            break
    body = "\n".join([f"# Style notes: {p.get('title') or ''}", "", notes, "",
                      *(["![A frame from the studied video]({image})", ""] if image else [])])
    content = dump_frontmatter({"title": f"Style notes: {p.get('title') or ''}", "kind": "reference",
                                "source": f"video style study of {p.get('project')}", "author": "user"}, body)
    try:
        out = await add_reference(loader, writer, skill, folder="style-studies", stem=proposal_id,
                                  title=f"Style notes: {p.get('title') or ''}",
                                  description="Style notes from a video the person likes, reviewed and approved.",
                                  source=f"video style study of {p.get('project')}",
                                  tags=["video", "style-study"], content=content, image=image, image_ext=".png",
                                  trust_reason="video_style_study_approved")
    except ReferenceLibraryError as exc:
        return False, str(exc.detail), {}
    reject_proposal(vault_dir, KIND, proposal_id)
    return True, str(p.get("title") or proposal.title), {"skill": out["skill"], "path": out["path"]}


async def reject_style_study_proposal(vault_dir: Any, proposal_id: str) -> tuple[bool, str, dict]:
    proposal = get_proposal(vault_dir, KIND, proposal_id)
    if proposal is None:
        return False, "proposal_not_found", {}
    reject_proposal(vault_dir, KIND, proposal_id)
    return True, proposal.title, {}
