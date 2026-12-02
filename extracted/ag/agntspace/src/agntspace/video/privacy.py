"""The privacy review before a video is exported (VID1-16 spec 7).

Reads the text on the screen in the KEPT parts of the edit, on this machine
(Tesseract), and lists every place where the screen shows something a person
may not want in a published video: an email address, a phone number, a card
number, a key or token, an identity number, a known person's full name. Each
finding is a region over a time range, anchored to the words spoken then.

Nothing is blurred or published silently. The person decides per finding:

* **Blur it** adds a ``blur`` effect (author ``user``) over that region for
  those words;
* **Keep** records the text as allowed in this project (``user_override``,
  Rule 27). Every finding with the same text is kept with it, and a later
  review does not flag that text again in this project.

The shapes of secrets come from ``infra/pii_redaction.find_spans`` (the same
set the logs are redacted with); which kinds are flagged, extra per-country
shapes and the sampling live in ``_meta/video-privacy/config/patterns.yaml``.
Only a masked copy of the text is stored.
"""

from __future__ import annotations

import asyncio
import hashlib
import importlib.util
import logging
import re
import secrets
import subprocess
from typing import Any

from agntspace.infra.pii_redaction import find_spans
from agntspace.infra.process_flags import no_window_kwargs
from agntspace.video.edit_config import _load
from agntspace.video.edit_list import NoTranscript
from agntspace.video.edit_store import EditConflict

log = logging.getLogger(__name__)

__all__ = ["PrivacyReviewService", "PrivacyUnavailable", "load_privacy_config", "mask", "match_words", "merge_frames",
           "text_hash"]

_KIND = "privacy_review"
_SKILL, _FILE = "video-privacy", "patterns.yaml"


class PrivacyUnavailable(RuntimeError):
    """No OCR engine on this machine. ``reason`` names which piece is
    missing: the Python wrapper (the ``ocr`` extra) or the Tesseract program,
    because each has a different fix."""

    def __init__(self, detail: str, reason: str = "video_privacy_ocr_unavailable") -> None:
        super().__init__(detail)
        self.reason = reason


def load_privacy_config(skills: Any = None) -> dict[str, Any]:
    return _load(skills, _SKILL, _FILE)


def text_hash(text: str) -> str:
    norm = "".join(str(text).casefold().split())
    return hashlib.sha256(norm.encode("utf-8")).hexdigest()[:24]


def mask(text: str) -> str:
    """The text with only enough left to recognise it: an email keeps its
    first letter and its domain's ending, anything else its first character
    and last two. Never the whole value."""
    t = str(text).strip()
    if "@" in t:
        local, _, domain = t.partition("@")
        ending = domain.rsplit(".", 1)[-1] if "." in domain else ""
        return f"{local[:1]}•••@•••.{ending}" if ending else f"{local[:1]}•••@•••"
    if len(t) <= 4:
        return t[:1] + "•" * max(0, len(t) - 1)
    return t[:1] + "•" * (len(t) - 3) + t[-2:]


# ── matching one frame ───────────────────────────────────────────────────


def _lines(words: list[dict[str, Any]]) -> list[tuple[str, list[tuple[int, int, dict[str, Any]]]]]:
    """Lines rebuilt from OCR words: the line's text and, per word, its
    character span in that text."""
    groups: dict[Any, list[dict[str, Any]]] = {}
    for w in words:
        groups.setdefault(tuple(w.get("line") or ()), []).append(w)
    out = []
    for items in groups.values():
        items.sort(key=lambda w: w["box"][0])
        text, spans = "", []
        for w in items:
            if text:
                text += " "
            spans.append((len(text), len(text) + len(w["text"]), w))
            text += w["text"]
        out.append((text, spans))
    return out


def _kind_for(found: str, cfg: dict[str, Any]) -> str | None:
    flag = cfg.get("flag") or {}
    if found in flag:
        return str(flag[found])
    if (found.endswith("_token") or found.endswith("_secret") or found.endswith("_refresh")) and cfg.get("tokens_as"):
        return str(cfg["tokens_as"])
    return None


def _name_patterns(names: list[str], min_parts: int) -> list[re.Pattern]:
    out = []
    for name in names:
        parts = [p for p in str(name).split() if p]
        if len(parts) < min_parts:
            continue
        body = r"\s+".join(re.escape(p) for p in parts)
        out.append(re.compile(rf"(?<!\w){body}(?!\w)", re.IGNORECASE | re.UNICODE))
    return out


def match_words(words: list[dict[str, Any]], cfg: dict[str, Any], *, names: list[str] | None = None,
                allowed: set[str] | None = None) -> list[dict[str, Any]]:
    """Findings in one frame's OCR words: ``{kind, text, box}`` with the box
    (x0, y0, x1, y1) in frame pixels. Text in ``allowed`` (hashes the person
    kept) is not flagged."""
    allowed = allowed or set()
    extra = [(str(kind), re.compile(rx)) for kind, rxs in (cfg.get("extra_patterns") or {}).items() for rx in rxs or []]
    name_cfg = cfg.get("names") or {}
    name_rx = _name_patterns(names or [], int(name_cfg.get("min_parts") or 2)) if name_cfg.get("enabled") else []
    found: list[dict[str, Any]] = []
    for line, spans in _lines(words):
        hits: list[tuple[str, int, int]] = []
        for kind, a, b in find_spans(line):
            shown = _kind_for(kind, cfg)
            if shown:
                hits.append((shown, a, b))
        for kind, rx in extra:
            hits += [(kind, m.start(), m.end()) for m in rx.finditer(line)]
        for rx in name_rx:
            hits += [("name", m.start(), m.end()) for m in rx.finditer(line)]
        taken: list[tuple[int, int]] = []
        for kind, a, b in sorted(hits, key=lambda h: (h[1], -(h[2] - h[1]))):
            if any(a < e and s < b for s, e in taken):
                continue
            taken.append((a, b))
            text = line[a:b]
            if text_hash(text) in allowed:
                continue
            boxes = [w["box"] for s, e, w in spans if s < b and a < e]
            if not boxes:
                continue
            box = (min(x[0] for x in boxes), min(x[1] for x in boxes), max(x[2] for x in boxes), max(x[3] for x in boxes))
            found.append({"kind": kind, "text": text, "box": box})
    return found


# ── joining readings over time ───────────────────────────────────────────


def _iou(a: tuple[int, ...], b: tuple[int, ...]) -> float:
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


def merge_frames(frames: list[tuple[int, list[dict[str, Any]]]], *, gap_ms: int, step_ms: int) -> list[dict[str, Any]]:
    """Readings ``(t_ms, findings)`` joined into findings over time: the same
    text in about the same place, seen again within ``gap_ms``, extends the
    finding; its box grows to cover every reading."""
    open_: list[dict[str, Any]] = []
    done: list[dict[str, Any]] = []
    for t, items in sorted(frames, key=lambda f: f[0]):
        for item in items:
            h = text_hash(item["text"])
            match = next((f for f in open_ if f["hash"] == h and t - f["last"] <= gap_ms and _iou(f["box"], item["box"]) > 0.2),
                         None)
            if match:
                match["last"] = t
                b = match["box"]
                match["box"] = (min(b[0], item["box"][0]), min(b[1], item["box"][1]), max(b[2], item["box"][2]),
                                max(b[3], item["box"][3]))
            else:
                open_.append({"hash": h, "kind": item["kind"], "text": item["text"], "box": item["box"], "first": t,
                              "last": t})
        still = []
        for f in open_:
            (still if t - f["last"] <= gap_ms else done).append(f)
        open_ = still
    done += open_
    for f in done:
        f["start_ms"], f["end_ms"] = f["first"], f["last"] + step_ms
    return sorted(done, key=lambda f: f["start_ms"])


def _words_for(words: list[dict[str, Any]], start_ms: int, end_ms: int) -> tuple[int, int]:
    inside = [w.get("idx", i) for i, w in enumerate(words)
              if int(w["end_ms"]) > start_ms and int(w["start_ms"]) < end_ms]
    if inside:
        return min(inside), max(inside)
    nearest = min(range(len(words)), key=lambda i: abs(int(words[i]["start_ms"]) - start_ms)) if words else 0
    return nearest, nearest


def _sample_times(kept: list[dict[str, Any]], step_ms: int, max_frames: int) -> list[int]:
    total = sum(max(0, int(r["end_ms"]) - int(r["start_ms"])) for r in kept)
    step = max(int(step_ms), -(-total // max(1, int(max_frames))) if total else int(step_ms))
    times = []
    for r in kept:
        t = int(r["start_ms"]) + step // 2
        while t < int(r["end_ms"]):
            times.append(t)
            t += step
    return times


# ── the job ──────────────────────────────────────────────────────────────


class PrivacyReviewService:
    def __init__(self, svc: Any, *, ocr: Any = None) -> None:
        self.svc = svc
        self.store = svc.store
        self.edit = svc.edit_list
        self._ocr = ocr

    def config(self) -> dict[str, Any]:
        return load_privacy_config(getattr(self.svc, "_skills", None))

    async def request(self, pid: str) -> dict[str, Any]:
        if await self.store.transcript_summary(pid) is None:
            raise NoTranscript(pid)
        active = await self.store.active_job(pid, kind=_KIND)
        if active is not None:
            return active
        job = await self.store.create_job(pid, kind=_KIND)
        queue = getattr(self.svc, "_work_queue", None)
        if queue is not None:
            wq_id = await queue.enqueue("video_privacy_review", {"job_id": job["id"]}, deduplicate=False)
            await self.store.update_job(job["id"], work_queue_id=wq_id)
        return await self.store.get_job(job["id"])  # type: ignore[return-value]

    async def state(self, pid: str) -> dict[str, Any]:
        """What the Renders tab, the Render prompt, the CLI and the agent read:
        ``not_run`` / ``running`` / ``failed`` / ``open`` (with counts) / ``clear``."""
        job = await self.store.latest_job(pid, kind=_KIND)
        findings = await self.store.findings(pid)
        counts = {s: sum(1 for f in findings if f["state"] == s) for s in ("open", "blurred", "kept")}
        if job is None:
            state = "not_run"
        elif job["status"] in ("queued", "running"):
            state = "running"
        elif job["status"] == "failed":
            state = "failed"
        elif job["status"] == "cancelled":
            state = "not_run"
        else:
            state = "open" if counts["open"] else "clear"
        return {"state": state, "counts": counts, "total": len(findings), "job": job, "findings": findings}

    def _ocr_words(self, png: bytes, lang: str | None, min_conf: float) -> list[dict[str, Any]] | None:
        if self._ocr is not None:
            return self._ocr(png, lang=lang, min_conf=min_conf)
        from agntspace.llm.ocr import words_with_boxes

        return words_with_boxes(png, lang=lang, min_conf=min_conf)

    def _lang(self, language: str | None, cfg: dict[str, Any]) -> str | None:
        want = str((cfg.get("ocr_langs") or {}).get((language or "").split("-")[0]) or "eng")
        if self._ocr is not None:
            return want
        from agntspace.llm.ocr import available_langs

        have = set(available_langs())
        if not have:
            return None
        return want if want in have else ("eng" if "eng" in have else None)

    async def run(self, job_id: str, *, names: list[str] | None = None) -> dict[str, Any]:
        job = await self.store.get_job(job_id)
        if job is None:
            return {"ok": False, "reason": "job_missing"}
        if job["status"] in ("completed", "cancelled"):
            return {"ok": True, "status": job["status"], "skipped": True}
        pid = job["video_project_id"]
        if job["cancel_requested"]:
            await self.store.update_job(job_id, status="cancelled")
            return {"ok": True, "status": "cancelled"}
        await self.store.update_job(job_id, status="running", phase="sample", progress=0.0, error_reason=None,
                                    error_detail=None)
        try:
            return await self._run(job_id, pid, names or [])
        except PrivacyUnavailable as exc:
            await self.store.update_job(job_id, status="failed", error_reason=exc.reason, error_detail=str(exc))
            return {"ok": False, "status": "failed", "reason": exc.reason}
        except _Cancelled:
            await self.store.update_job(job_id, status="cancelled")
            return {"ok": True, "status": "cancelled"}
        except Exception as exc:
            await self.store.update_job(job_id, status="failed", error_reason="video_privacy_review_failed",
                                        error_detail=f"{type(exc).__name__}: {exc}"[:2000])
            raise

    async def _run(self, job_id: str, pid: str, names: list[str]) -> dict[str, Any]:
        from agntspace.infra.ffmpeg import resolve

        cfg = self.config()
        status = resolve()
        if not status.get("ok"):
            raise RuntimeError(f"FFmpeg is not usable: {status.get('reason')}")
        ff = str(status["ffmpeg"])
        state = await self.edit.state(pid)
        project = await self.store.get_project(pid)
        role = "screen" if (project or {}).get("layout") == "two_files" else "combined"
        source = await self.store.get_source(pid, role)
        if source is None:
            raise RuntimeError(f"The {role} recording is missing.")
        path = self.svc.source_path(source)
        probe = source.get("probe") or {}
        width, height = int(probe.get("width") or 1920), int(probe.get("height") or 1080)
        offset = int((project or {}).get("sync_offset_ms") or 0) if role == "screen" else 0
        if self._ocr is None and importlib.util.find_spec("pytesseract") is None:
            raise PrivacyUnavailable("The OCR package (pytesseract) is not installed in this AgntSpace, so the screen "
                                     "cannot be read.", reason="video_privacy_ocr_package_missing")
        lang = self._lang(state.get("language"), cfg)
        if lang is None:
            raise PrivacyUnavailable("Tesseract OCR is not installed on this computer, so the screen cannot be read.")
        step = int(cfg.get("sample_ms") or 1000)
        times = _sample_times(state["kept_ranges"], step, int(cfg.get("max_frames") or 900))
        allowed = {f["text_hash"] for f in await self.store.findings(pid) if f["state"] == "kept"}
        frames: list[tuple[int, list[dict[str, Any]]]] = []
        await self.store.update_job(job_id, phase="ocr", progress=0.05)
        for k, t in enumerate(times):
            if k % 10 == 0:
                job = await self.store.get_job(job_id)
                if job and job.get("cancel_requested"):
                    raise _Cancelled()
                await self.store.update_job(job_id, progress=0.05 + 0.9 * k / max(1, len(times)))
            png = await asyncio.to_thread(_frame_png, ff, path, max(0, t - offset))
            if not png:
                continue
            words = await asyncio.to_thread(self._ocr_words, png, lang, float(cfg.get("min_conf") or 55))
            if words is None:
                raise PrivacyUnavailable("Tesseract OCR could not read the screen on this computer.")
            hits = match_words(words, cfg, names=names, allowed=allowed)
            if hits:
                frames.append((t, hits))
        await self.store.update_job(job_id, phase="match", progress=0.96)
        merged = merge_frames(frames, gap_ms=int(cfg.get("merge_gap_ms") or 1500), step_ms=step)
        previous = {f["text_hash"]: f for f in await self.store.findings(pid)}
        all_words = await self.store.all_words(pid)
        rows = []
        for f in merged:
            x0, y0, x1, y1 = f["box"]
            region = {"x": max(0.0, x0 / width), "y": max(0.0, y0 / height),
                      "w": min(1.0, (x1 - x0) / width), "h": min(1.0, (y1 - y0) / height)}
            a, b = _words_for(all_words, f["start_ms"], f["end_ms"])
            before = previous.get(f["hash"])
            decided = before if before and before["state"] in ("blurred",) else None
            rows.append({"id": f"pf_{secrets.token_hex(4)}", "kind": f["kind"], "masked": mask(f["text"]),
                         "text_hash": f["hash"], "region": region, "start_ms": f["start_ms"], "end_ms": f["end_ms"],
                         "start_word": a, "end_word": b, "state": decided["state"] if decided else "open",
                         "effect_id": decided["effect_id"] if decided else None,
                         "source": decided["source"] if decided else None,
                         "decided_at": decided["decided_at"] if decided else None})
        # Kept text is not flagged again, but the decision stays on record.
        rows += [{**f, "id": f["id"]} for f in previous.values() if f["state"] == "kept"]
        await self.store.replace_findings(pid, state["document"]["transcript_id"], rows)
        await self.store.update_job(job_id, status="completed", progress=1.0, phase="done")
        open_n = sum(1 for r in rows if r["state"] == "open")
        self.svc._emit("system", "video_privacy_review_done", "The privacy review of a recording finished",
                       {"project": pid, "frames": len(times), "findings": len(rows), "open": open_n})
        return {"ok": True, "status": "completed", "frames": len(times), "findings": len(rows), "open": open_n}

    # ── decisions ─────────────────────────────────────────────────────

    async def decide(self, pid: str, fid: str, action: str) -> dict[str, Any]:
        """``blur``: a blur effect over the finding for its words (one
        revision by the person). ``keep``: this text is allowed here; every
        finding with the same text is kept too (a ``user_override``
        correction, read back by the next review)."""
        finding = await self.store.get_finding(pid, fid)
        if finding is None:
            raise KeyError(fid)
        if action == "keep":
            same = [f["id"] for f in await self.store.findings(pid) if f["text_hash"] == finding["text_hash"]]
            await self.store.decide_findings(pid, same, state="kept", source="user_override")
            return {"finding": await self.store.get_finding(pid, fid), "kept": len(same)}
        if action != "blur":
            raise ValueError(action)
        pad = float(self.config().get("region_pad") or 0.01)
        r = finding["region"]
        region = {"x": max(0.0, r["x"] - pad), "y": max(0.0, r["y"] - pad)}
        region["w"] = min(1.0 - region["x"], r["w"] + 2 * pad)
        region["h"] = min(1.0 - region["y"], r["h"] + 2 * pad)
        for _attempt in range(2):
            state = await self.edit.state(pid)
            before = {e["id"] for e in state["effects"]}
            try:
                out = await self.edit.apply(pid, base_revision=state["head_revision"], author="user",
                                            summary="Privacy review: blur", ops=[{
                                                "op": "add_effect", "type": "blur", "region": region,
                                                "start_word": finding["start_word"], "end_word": finding["end_word"],
                                                "why": f"Privacy review: {finding['kind']} on screen"}])
            except EditConflict:
                continue
            effect = next((e["id"] for e in out["effects"] if e["id"] not in before), None)
            await self.store.decide_findings(pid, [fid], state="blurred", source="user", effect_id=effect)
            return {"finding": await self.store.get_finding(pid, fid), "effect_id": effect, "edit": out}
        raise EditConflict(None)


class _Cancelled(Exception):
    pass


def _frame_png(ff: str, path: Any, t_ms: int) -> bytes:
    res = subprocess.run([ff, "-hide_banner", "-loglevel", "error", "-ss", f"{t_ms / 1000:.3f}", "-i", str(path),
                          "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"],
                         capture_output=True, timeout=60, check=False, **no_window_kwargs())
    return res.stdout if res.returncode == 0 else b""
