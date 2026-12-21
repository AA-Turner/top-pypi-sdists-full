"""
Signal envelope: what a sentinel hands Dhruv for one signal, in its own terms (local_ai_guardian
docs/plans/active/mission-views-from-dna-2026-12-20.md, step 9).

Until now every sentinel dressed its signals as an AIOps incident manifest (source_pod, namespace, fault_pattern,
severity, log_chunk_trace, detected_errors), because Dhruv's intake read only that shape: a Telegram post's text
went into detected_errors, a company to prospect became a "workload". The envelope says what the signal is:

    "signal": {
      "signal_envelope": 1,
      "sentinel": "kobra/telegram-inbound-signals",     owner/spec id
      "channel": "telegram",                            cluster | mail | telegram | web | request
      "entity": "lead-tg-...",                          what the mission is about (a workload, a company, a sender)
      "reference": "tg-123-4567",                       this signal's own id (a log line's incident, a message id)
      "subject": "Telegram buy lead: RTX 3090",         one line for titles
      "text": "...",                                    what classifiers and people read
      "thread_key": "tg-123-4567",                      the thread it belongs to (mail thread, post and replies)
      "occurred_at": "2026-12-21T09:00:00+00:00",
      "source_user": "...", "purpose_code": "B2B_LEAD_QUALIFICATION", "purpose_declared": true,
      "fields": {...}                                   the record's own fields (side, item, price, ...)
    }

A record carries it as record["signal"] or content_payload["signal"]. signal_view(record) reads either an envelope
or the old manifest the same way, so readers move to it before every producer does.
"""
import datetime
from typing import Any, Dict, List, Optional

ENVELOPE_VERSION = 1
CHANNELS = ("cluster", "mail", "telegram", "web", "request")
REQUIRED = ("sentinel", "channel", "entity", "reference", "subject")
TEXT_KEYS = REQUIRED + ("text", "thread_key", "occurred_at", "source_user", "purpose_code")
# The old manifest's source_pod, for the channel of a record that has no envelope yet
_LEGACY_CHANNEL = {"mailroom": "mail", "kobra": "telegram"}


def envelope(*, sentinel: str, channel: str, entity: str, reference: str, subject: str, text: str = "",
             thread_key: Optional[str] = None, occurred_at: Optional[str] = None, source_user: Optional[str] = None,
             purpose_code: Optional[str] = None, purpose_declared: bool = False,
             fields: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """One signal's envelope. Raises ValueError when it would not validate."""
    env: Dict[str, Any] = {
        "signal_envelope": ENVELOPE_VERSION, "sentinel": sentinel, "channel": channel, "entity": entity,
        "reference": reference, "subject": subject, "text": text or "",
        "occurred_at": occurred_at or datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
    }
    for k, v in (("thread_key", thread_key), ("source_user", source_user), ("purpose_code", purpose_code)):
        if v not in (None, ""):
            env[k] = v
    if purpose_declared:
        env["purpose_declared"] = True
    if fields:
        env["fields"] = dict(fields)
    errors = validate_envelope(env)
    if errors:
        raise ValueError("; ".join(errors))
    return env


def validate_envelope(env: Any, where: str = "signal") -> List[str]:
    """Problems with an envelope ([] when fine)."""
    if not isinstance(env, dict):
        return [f"{where} must be an object"]
    errors: List[str] = []
    if env.get("signal_envelope") != ENVELOPE_VERSION:
        errors.append(f"{where}.signal_envelope must be {ENVELOPE_VERSION}")
    for k in REQUIRED:
        if not isinstance(env.get(k), str) or not env[k].strip():
            errors.append(f"{where}.{k} is required (a non-empty string)")
    if isinstance(env.get("channel"), str) and env["channel"] and env["channel"] not in CHANNELS:
        errors.append(f"{where}.channel must be one of {', '.join(CHANNELS)}")
    for k in TEXT_KEYS:
        if k in env and env[k] is not None and not isinstance(env[k], str):
            errors.append(f"{where}.{k} must be a string")
    if "purpose_declared" in env and not isinstance(env["purpose_declared"], bool):
        errors.append(f"{where}.purpose_declared must be true or false")
    if "fields" in env and not isinstance(env["fields"], dict):
        errors.append(f"{where}.fields must be an object")
    return errors


def envelope_of(record: Any) -> Optional[Dict[str, Any]]:
    """The record's envelope (record["signal"], else content_payload["signal"]), or None."""
    if not isinstance(record, dict):
        return None
    cp = record.get("content_payload") if isinstance(record.get("content_payload"), dict) else {}
    for env in (record.get("signal"), cp.get("signal")):
        if isinstance(env, dict) and env.get("signal_envelope"):
            return env
    return None


def signal_view(record: Any) -> Dict[str, Any]:
    """The signal as readers need it, from an envelope or from the old incident manifest:
    {channel, sentinel, entity, reference, subject, text, thread_key, occurred_at, source_user, purpose_code,
    purpose_declared, fields, enveloped}. Values the record does not give are None ({} for fields)."""
    env = envelope_of(record)
    if env is not None:
        view = {k: env.get(k) for k in TEXT_KEYS}
        view.update({"purpose_declared": env.get("purpose_declared") is True,
                     "fields": dict(env.get("fields") or {}), "enveloped": True})
        return view
    rec = record if isinstance(record, dict) else {}
    cp = rec.get("content_payload") if isinstance(rec.get("content_payload"), dict) else rec
    raw = cp.get("raw_attributes") if isinstance(cp.get("raw_attributes"), dict) else {}
    errors = cp.get("detected_errors") if isinstance(cp.get("detected_errors"), list) else []
    pod = str(cp.get("source_pod") or "").strip().lower()
    source = str(raw.get("source") or "").strip().lower()
    channel = _LEGACY_CHANNEL.get(pod) or (source if source in CHANNELS else None) or ("cluster" if pod else None)
    return {
        "channel": channel,
        "sentinel": pod or None,
        "entity": cp.get("canonical_id"),
        "reference": cp.get("mission_reference_id"),
        "subject": cp.get("short_description") or raw.get("title"),
        "text": cp.get("log_chunk_trace") or (str(errors[0]) if errors else None),
        "thread_key": cp.get("thread_key"),
        "occurred_at": cp.get("occurred_at"),
        "source_user": cp.get("source_user") or raw.get("sender"),
        "purpose_code": cp.get("purpose_code"),
        "purpose_declared": cp.get("purpose_declared") is True,
        "fields": {},
        "enveloped": False,
    }
