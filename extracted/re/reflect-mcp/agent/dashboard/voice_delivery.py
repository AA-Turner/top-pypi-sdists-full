# @scry.entry
# id: code.voice-delivery-claim~6a5b5d19
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:voice", "voice", "topic:delivery", "delivery",
#        "scope:dashboard", "dashboard", "claim", "turn-queue",
#        "duplicate-result", "report-notice"]
# summary: >
#   Who may tell the Overseer an ask result or a report notice, so each
#   reaches it at most once (originator bug 8f0b6a1c, 2026-12-19). A
#   page claims an item just before its turn queue sends it (POST
#   /voice/deliver/claim); the claim marks a job delivered, and a job
#   that is already delivered (by another page, or read out through
#   list_reflect_asks) is refused. While the voice session that made an
#   ask is open, only that session wins its result; once it has ended,
#   the first live page does. Report notices are claimed per user and
#   report id. A page whose call ends before it sent a claimed item
#   gives the claim back (POST /voice/deliver/unclaim). Also: claim
#   before send, delivered once, double delivery, two pages one control
#   session, live check page, owner session, delivered_via,
#   list_reflect_asks delivered, unclaim, report notice once per user.
# rationale: >
#   Each page kept its own delivered set and the server's flag was only
#   written after the send and never read before it, so two pages both
#   spoke one result, and a result read through list_reflect_asks was
#   injected again at the next pause.
# applies: >
#   changing how ask results or report notices reach the Overseer,
#   debugging a result spoken twice, adding a delivery path, running a
#   live check beside the originator's call
# seeded_questions:
#   - "How does /voice make sure a result is told only once?"
#   - "Which page delivers an ask result when two are live?"
#   - "voice deliver claim unclaim"
#   - "Does list_reflect_asks mark a result delivered?"
# @scry.entry.end
"""Claims on ask results and report notices: each reaches the Overseer
at most once (see the marker above)."""

from __future__ import annotations

import threading
import time
from typing import Callable, Iterable, Optional

# Report claims are kept this long, then forgotten. The feed seeds no
# notices and only offers new items, so an old claim is never asked for.
REPORT_CLAIM_KEEP_S: float = 6 * 3600

# Most report claims kept; the oldest go first.
REPORT_CLAIM_CAP: int = 2000

TERMINAL = ("done", "error", "cancelled", "timeout", "turn_limit")


def _iso_now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


class Delivery:
    """Claims for one dashboard process.

    Job claims live on the job records (delivered, delivered_at,
    delivered_via, delivered_to), so they are saved with the job store.
    Report claims live here, in memory: a restart forgets them, which
    can at worst give one notice twice.
    """

    def __init__(self, now: Callable[[], float] = time.time) -> None:
        self._now = now
        self._lock = threading.Lock()
        # (user, report_id) -> (voice session id, claimed at)
        self._reports: dict[tuple[str, str], tuple[str, float]] = {}
        # (user, track update id) -> (voice session id, claimed at). A
        # track update goes to one page, so two open tabs of the same
        # call do not both say it.
        self._updates: dict[tuple[str, str], tuple[str, float]] = {}

    # ── jobs ──────────────────────────────────────────────────────────
    @staticmethod
    def job_refusal(job: Optional[dict], session_id: str,
                    session_open: Callable[[str], bool]) -> str:
        """Why session_id may not tell this job's result now ('' = it
        may): unknown, running, delivered, or owner_live (the session
        that made the ask is still open and is not this one)."""
        if job is None:
            return "unknown"
        if job.get("status") not in TERMINAL:
            return "running"
        if job.get("delivered"):
            return "delivered"
        owner = job.get("voice_session_id") or ""
        if owner and owner != session_id and session_open(owner):
            return "owner_live"
        return ""

    def claim(self, *, jobs: dict, job_ids: Iterable[str],
              report_ids: Iterable[str], user: str, session_id: str,
              session_open: Callable[[str], bool],
              update_ids: Iterable[str] = (),
              update_said: Optional[Callable[[str], bool]] = None) -> dict:
        """Claim what a page is about to send. Returns {jobs: [won ids],
        reports: [won ids], updates: [won ids], refused: {id: reason}}.
        A won job is marked delivered by this session. A track update is
        won by the first page to claim it; ``update_said(id)`` says the
        Overseer has said it already (ask_updates.spoken_ids)."""
        won_jobs, won_reports, won_updates, refused = [], [], [], {}
        for jid in job_ids:
            jid = str(jid or "")
            job = jobs.get(jid)
            why = self.job_refusal(job, session_id, session_open)
            if why:
                refused[jid] = why
                continue
            job["delivered"] = True
            job["delivered_at"] = _iso_now()
            job["delivered_via"] = "inject"
            job["delivered_to"] = session_id
            won_jobs.append(jid)
        now = self._now()
        with self._lock:
            self._forget_old(now)
            for rid in report_ids:
                rid = str(rid or "")
                if not rid:
                    continue
                key = (user, rid)
                if key in self._reports:
                    refused[rid] = "delivered"
                    continue
                self._reports[key] = (session_id, now)
                won_reports.append(rid)
            for uid in update_ids:
                uid = str(uid or "")
                if not uid:
                    continue
                key = (user, uid)
                if key in self._updates or (update_said and update_said(uid)):
                    refused[uid] = "delivered"
                    continue
                self._updates[key] = (session_id, now)
                won_updates.append(uid)
        return {"jobs": won_jobs, "reports": won_reports,
                "updates": won_updates, "refused": refused}

    def unclaim(self, *, jobs: dict, job_ids: Iterable[str],
                report_ids: Iterable[str], user: str,
                session_id: str, update_ids: Iterable[str] = ()) -> dict:
        """Give back claims this session won but never sent (its call
        ended first). Only a claim this session holds is given back.
        Returns {jobs: [ids], reports: [ids], updates: [ids]} given
        back."""
        back_jobs, back_reports, back_updates = [], [], []
        for jid in job_ids:
            jid = str(jid or "")
            job = jobs.get(jid)
            if (job is None or not job.get("delivered")
                    or job.get("delivered_via") != "inject"
                    or job.get("delivered_to") != session_id):
                continue
            job["delivered"] = False
            for k in ("delivered_at", "delivered_via", "delivered_to"):
                job.pop(k, None)
            back_jobs.append(jid)
        with self._lock:
            for rid in report_ids:
                key = (user, str(rid or ""))
                held = self._reports.get(key)
                if held is not None and held[0] == session_id:
                    del self._reports[key]
                    back_reports.append(key[1])
            for uid in update_ids:
                key = (user, str(uid or ""))
                held = self._updates.get(key)
                if held is not None and held[0] == session_id:
                    del self._updates[key]
                    back_updates.append(key[1])
        return {"jobs": back_jobs, "reports": back_reports,
                "updates": back_updates}

    def _forget_old(self, now: float) -> None:
        old = [k for k, (_s, at) in self._reports.items()
               if now - at > REPORT_CLAIM_KEEP_S]
        for k in old:
            del self._reports[k]
        for k in [k for k, (_s, at) in self._updates.items()
                  if now - at > REPORT_CLAIM_KEEP_S]:
            del self._updates[k]
        if len(self._reports) > REPORT_CLAIM_CAP:
            by_age = sorted(self._reports.items(), key=lambda kv: kv[1][1])
            for k, _v in by_age[:len(self._reports) - REPORT_CLAIM_CAP]:
                del self._reports[k]


def mark_told(jobs: Iterable[dict], via: str) -> list[str]:
    """Mark finished, undelivered jobs delivered because their result
    reached the Overseer another way (via, e.g. list_reflect_asks).
    Returns the ids marked."""
    marked = []
    for job in jobs:
        if (job.get("status") in TERMINAL and job.get("status") != "cancelled"
                and not job.get("delivered")):
            job["delivered"] = True
            job["delivered_at"] = _iso_now()
            job["delivered_via"] = via
            marked.append(job.get("job_id") or "")
    return marked
