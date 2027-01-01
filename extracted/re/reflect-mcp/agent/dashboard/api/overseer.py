# @scry.entry
# id: code.dashboard-api-overseer~ce260195
# kind: code
# status: active
# weight: 0.5
# tags: ["topic:dashboard", "dashboard", "topic:api", "api", "topic:overseer", "overseer",
#        "topic:suggestions", "suggestions", "scope:reflect-mcp", "reflect-mcp"]
# summary: >
#   GET and PUT /api/v1/overseer/tip: whether this user has been shown the
#   Overseer's tip ("Did you know I can act on this page?"), kept per user
#   in the settings store under overseer.tip_seen so it shows once, on any
#   browser. Also POST and GET /api/v1/overseer/learned: the append-only
#   record (agent/runtime/state/overseer-learned.jsonl) of the filters a
#   user asked for on a page, and the labels asked for at least 3 times in
#   30 days (learned chips, clock badge). Also: tip seen, overseer tip,
#   suggestions API, learned chips, overseer-learned.
# rationale: >
#   The tip shows once per user, not once per browser (design R11a, 6).
# applies: >
#   changing when the tip counts as seen, adding an Overseer drawer setting
# seeded_questions:
#   - "Where is the Overseer tip's seen state stored?"
#   - "overseer.tip_seen"
# @scry.entry.end
"""/api/v1/overseer/*: what the Overseer drawer keeps per user."""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from agent.dashboard import user_settings
from agent.dashboard.core.paths import PATHS

TIP_KEY = "overseer.tip_seen"

# Learned chips (design R11a, 5.2).
MIN_RUNS = 3
WINDOW_DAYS = 30
MAX_LABELS = 6
MAX_LABEL_CHARS = 40
PAGES_DIR = Path(__file__).resolve().parents[1] / "pages"


class OverseerTip(BaseModel):
    seen: bool


class LearnedRun(BaseModel):
    page: str
    label: str


class LearnedRecorded(BaseModel):
    recorded: bool


class LearnedLabels(BaseModel):
    labels: list[str]


@lru_cache(maxsize=1)
def _pages() -> frozenset[str]:
    """The page keys that have a descriptor."""
    return frozenset(json.loads(p.read_text())["page"] for p in PAGES_DIR.glob("*.json"))


def record_path(root: Path) -> Path:
    """Append-only and never trimmed (wake.md Entry 0018)."""
    return root / "agent" / "runtime" / "state" / "overseer-learned.jsonl"


def record(root: Path, email: str, page: str, label: str) -> None:
    path = record_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    row = {"t": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "user": email.strip().lower(), "page": page, "label": label}
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row) + "\n")


def learned(root: Path, email: str, page: str, now: datetime | None = None) -> list[str]:
    """This user's labels on this page with at least MIN_RUNS rows in the
    window: most rows first, the newest first among equals."""
    since = ((now or datetime.now(timezone.utc)) - timedelta(days=WINDOW_DAYS)).strftime("%Y-%m-%dT%H:%M:%SZ")
    user = email.strip().lower()
    seen: dict[str, tuple[int, str, int]] = {}  # label -> (rows, newest t, newest line)
    try:
        lines = record_path(root).read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    for n, line in enumerate(lines):
        try:
            row = json.loads(line)
            if row["user"] != user or row["page"] != page or row["t"] < since:
                continue
            label = str(row["label"])
            seen[label] = (seen.get(label, (0, "", 0))[0] + 1, row["t"], n)
        except (ValueError, KeyError, TypeError):
            continue
    often = [(v, label) for label, v in seen.items() if v[0] >= MIN_RUNS]
    return [label for _, label in sorted(often, reverse=True)][:MAX_LABELS]


def tip_seen(email: str | None) -> bool:
    return user_settings.get(PATHS.root, email).get(TIP_KEY) is True


def build_router(require_user) -> APIRouter:
    r = APIRouter()

    @r.get("/overseer/tip", response_model=OverseerTip, operation_id="get_overseer_tip")
    def get_overseer_tip(email: str = Depends(require_user)):
        return OverseerTip(seen=tip_seen(email))

    @r.put("/overseer/tip", response_model=OverseerTip, operation_id="set_overseer_tip")
    def set_overseer_tip(body: OverseerTip, email: str = Depends(require_user)):
        user_settings.put(PATHS.root, email, {TIP_KEY: True if body.seen else None})
        return OverseerTip(seen=tip_seen(email))

    @r.post("/overseer/learned", response_model=LearnedRecorded, operation_id="record_overseer_learned")
    def record_learned(body: LearnedRun, email: str = Depends(require_user)):
        if body.page not in _pages():
            raise HTTPException(404, "no such page")
        if not body.label.strip() or len(body.label) > MAX_LABEL_CHARS or "\n" in body.label or "\r" in body.label:
            raise HTTPException(422, "a label is one line of 1 to 40 characters")
        record(PATHS.root, email, body.page, body.label)
        return LearnedRecorded(recorded=True)

    @r.get("/overseer/learned", response_model=LearnedLabels, operation_id="get_overseer_learned")
    def get_learned(page: str, email: str = Depends(require_user)):
        return LearnedLabels(labels=learned(PATHS.root, email, page))

    return r
