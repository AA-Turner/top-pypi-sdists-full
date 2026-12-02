"""Which model produced a receipt draft.

The name is the model that answered, taken from the LLM response. A name
the receipt JSON itself contains is not a model and is never kept. Rows
written before this field existed stay blank unless an activity event
from that read already names the model and the file. A missing name is
left empty — the current default model is not a substitute.
"""

from __future__ import annotations

import json
import logging
import time
from datetime import datetime
from pathlib import Path

log = logging.getLogger(__name__)

# What the segmented-read log used to write when no model was passed in.
# It is not a model id.
_UNSTATED = "(provider default)"
# A segmented read and the ingest event that filed its draft.
_WINDOW_SECONDS = 600
_CACHE_SECONDS = 30.0
_cache: dict[str, object] = {"at": 0.0, "models": {}}


def stated_model(value: object) -> str:
    """A model id worth showing. Empty when the value does not name one."""
    text = str(value or "").strip()
    if not text or text == _UNSTATED:
        return ""
    return text


def stamp_answered_model(parsed: dict, *candidates: object) -> dict:
    """Record the model that produced ``parsed``.

    The first candidate that names a model wins (the response's own
    ``model``, then the model the call asked for). Any ``_extraction_model``
    already in the JSON is dropped: that key would be the model's claim
    about itself, not the call that ran.
    """
    parsed.pop("_extraction_model", None)
    for candidate in candidates:
        model = stated_model(candidate)
        if model:
            parsed["_extraction_model"] = model
            return parsed
    return parsed


def consensus_model(*parts: object, fallback: object = "") -> str:
    """One display string for the calls that built a segmented read.

    A single distinct model is that model. Several are listed in the
    order they answered, because dropping one would hide a reader that
    actually ran. No names at all falls back to the model the pass was
    asked to use, or empty.
    """
    found: list[str] = []
    for part in parts:
        if isinstance(part, dict):
            text = stated_model(part.get("_extraction_model"))
        else:
            text = stated_model(part)
        if text and text not in found:
            found.append(text)
    if found:
        return ", ".join(found)
    return stated_model(fallback)


def _basename(value: object) -> str:
    raw = str(value or "").replace("\\", "/").strip()
    if not raw:
        return ""
    return Path(raw).name


def _details(value: object) -> dict:
    if isinstance(value, dict):
        return value
    if not isinstance(value, str) or not value.strip():
        return {}
    try:
        parsed = json.loads(value)
    except (ValueError, TypeError):
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _when(value: object) -> datetime | None:
    try:
        return datetime.fromisoformat(str(value))
    except (TypeError, ValueError):
        return None


def models_from_activity_rows(rows: list[tuple]) -> dict[str, str]:
    """``draft_id → model`` from receipt activity, or nothing when the join is not unique.

    ``rows`` are ``(action, ts, details)``. A ``receipt_ingested`` event
    that already carries ``extraction_model`` is that draft's model. An
    older event is joined to the segmented read of the same file only
    when exactly one model was recorded within ten minutes. Two different
    models for one file are left blank.
    """
    segmented: list[tuple[datetime, str, str]] = []
    ingested: list[tuple[datetime, str, set[str], str]] = []
    for action, ts, details in rows:
        data = _details(details)
        when = _when(ts)
        if when is None:
            continue
        if action == "receipt_segmented_read":
            name = _basename(data.get("filename"))
            model = stated_model(data.get("model"))
            if name and model:
                segmented.append((when, name, model))
        elif action == "receipt_ingested":
            draft_id = str(data.get("draft_id") or "").strip()
            if not draft_id:
                continue
            names = {
                n for n in (
                    _basename(data.get("filename")),
                    _basename(data.get("source_file")),
                    _basename(data.get("source_logical_path")),
                ) if n
            }
            direct = stated_model(data.get("extraction_model"))
            ingested.append((when, draft_id, names, direct))

    out: dict[str, str] = {}
    for when, draft_id, names, direct in sorted(ingested, key=lambda row: row[0]):
        model = direct
        if not model and names:
            matched: list[str] = []
            for read_at, filename, read_model in segmented:
                if filename not in names:
                    continue
                try:
                    delta = abs((read_at - when).total_seconds())
                except TypeError:
                    # A naive stamp and an offset stamp are not comparable.
                    # Skipping the pair keeps every other draft's model.
                    continue
                if delta > _WINDOW_SECONDS:
                    continue
                if read_model not in matched:
                    matched.append(read_model)
            if len(matched) == 1:
                model = matched[0]
        if model:
            out[draft_id] = model
    return out


async def load_recorded_models(activity: object) -> dict[str, str]:
    """Models already written on receipt activity events. Cached briefly.

    Empty when activity is unwired. A query failure is logged and returns
    empty — the card then shows only a model stored on the row itself.
    """
    now = time.monotonic()
    cached = _cache.get("models")
    if isinstance(cached, dict) and now - float(_cache["at"]) < _CACHE_SECONDS:
        return cached  # type: ignore[return-value]
    models: dict[str, str] = {}
    db = getattr(activity, "_db", None) if activity is not None else None
    if db is not None:
        try:
            cur = await db.execute(
                "SELECT action, ts, details FROM activity_events "
                "WHERE action IN ('receipt_ingested', 'receipt_segmented_read')",
            )
            rows = await cur.fetchall()
            await cur.close()
            models = models_from_activity_rows(list(rows))
        except Exception:
            log.warning("extraction model lookup failed", exc_info=True)
            models = {}
    _cache["at"] = now
    _cache["models"] = models
    return models


def clear_recorded_model_cache() -> None:
    """Test hook. The cache is process-wide and would hide a fixture row."""
    _cache["at"] = 0.0
    _cache["models"] = {}


async def overlay_recorded_models(rows: list[dict], activity: object) -> None:
    """Fill a blank ``extraction_model`` from the activity record of that draft.

    A model already stored on the row is left as it is. No row is written.
    """
    if not any(not stated_model(row.get("extraction_model")) for row in rows):
        return
    recorded = await load_recorded_models(activity)
    if not recorded:
        return
    for row in rows:
        if stated_model(row.get("extraction_model")):
            continue
        model = recorded.get(str(row.get("txn_id") or ""))
        if model:
            row["extraction_model"] = model
