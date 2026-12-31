"""
Personal-data masking through the platform's Presidio service.

    from guardianhub.privacy import mask_texts, PrivacyUnavailable

    masked, counts = await mask_texts(["Hi, I'm Priya (+91 98100 12345)"])
    # → ["Hi, I'm <PERSON> (<PHONE_NUMBER>)"], {"PERSON": 1, "PHONE_NUMBER": 1}

Presidio recognises the kinds of personal data; the purpose says which of them are masked. A caller keeps no patterns
of its own. Without a purpose's list there are two profiles: "identifiers" (PAN, Aadhaar, GSTIN, bank account, card)
and "personal" (those and names, contact details, places).

1. Every model call (LLMWorker.chat_completion) is masked before it leaves the service, so the model and the traces
   see the tags. Inside a mission: the kinds its purpose lists (DpdpPurpose.masked_entities); a purpose that lists
   none, or no mission: "identifiers". LLM_MASKING says what happens when that cannot be done: "enforce" (default)
   does not make the call, "warn" makes it unmasked and logs it, "off" does not mask.
   A task given to an OpenClaw agent (GatewayInterrogatorSpark) is masked the same way: that agent calls its model
   outside the SDK. What its tools return is the tool's to mask: mask_for_model.
2. A pipeline about to store text masks it first. A sentinel's "privacy" block sets how; masking is on unless the
   block says "mask_pii": false:

    "privacy": {"entities": [...], "fail_closed": true}

mode "replace_with_entity" (default) replaces each match with its type tag, which is what ML training needs;
"mask" keeps Presidio's partial masks. With fail_closed (default) an unreachable or failing Presidio raises
PrivacyUnavailable, so the caller stores nothing rather than unmasked text.
"""
import asyncio
import contextvars
import hashlib
import os
from collections import OrderedDict
from contextlib import contextmanager
from typing import Any, Dict, Iterable, List, Optional, Tuple

import httpx

from guardianhub import get_logger
from guardianhub.config.settings import settings

logger = get_logger(__name__)

PERSONAL, IDENTIFIERS = "personal", "identifiers"      # Presidio's profiles (its policy.py says what each covers)
_DEFAULT_URL = "http://presidio-service.yantram-mind.svc.cluster.local:5001"
_BATCH = int(os.getenv("PRESIDIO_BATCH_SIZE", "50"))
_TIMEOUT_S = float(os.getenv("PRESIDIO_TIMEOUT_S", "120"))


class PrivacyUnavailable(RuntimeError):
    """Masking was required but could not be done; the text must not be stored."""


def presidio_base_url() -> str:
    url = None
    try:
        url = settings.endpoints.get("PRESIDIO_SERVICE_URL")
    except Exception:
        url = None
    url = (url or os.getenv("PRESIDIO_SERVICE_URL") or _DEFAULT_URL).rstrip("/")
    # Existing deployments configure the analyze endpoint itself (".../analyze")
    for suffix in ("/analyze", "/anonymize"):
        if url.endswith(suffix):
            url = url[: -len(suffix)]
    return url


def privacy_settings(spec_privacy: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Normalized sentinel-spec privacy block: {mask_pii, entities, fail_closed, mode, score_threshold}."""
    p = dict(spec_privacy or {})
    return {
        "mask_pii": bool(p.get("mask_pii", True)),
        "entities": list(p.get("entities") or []) or None,
        "fail_closed": bool(p.get("fail_closed", True)),
        "mode": p.get("mode") or "replace_with_entity",
        "score_threshold": p.get("score_threshold"),
    }


async def mask_texts(texts: Iterable[str], entities: Optional[List[str]] = None, *,
                     mode: str = "replace_with_entity", fail_closed: bool = True,
                     score_threshold: Optional[float] = None, profile: str = PERSONAL,
                     timeout_s: Optional[float] = None, base_url: Optional[str] = None) -> Tuple[List[str], Dict[str, int]]:
    """Masked copies of texts (same order) and the entity counts found: the profile's entities, or the caller's own
    list. On failure: raises PrivacyUnavailable
    when fail_closed, else logs and returns the texts unchanged with counts {"_unmasked": n}."""
    items = ["" if t is None else str(t) for t in texts]
    if not items:
        return [], {}
    url = f"{base_url or presidio_base_url()}/anonymize/batch"
    what = {"entities": list(entities)} if entities else {"profile": profile}
    out: List[str] = []
    totals: Dict[str, int] = {}
    try:
        async with httpx.AsyncClient(timeout=timeout_s or _TIMEOUT_S) as client:
            for i in range(0, len(items), _BATCH):
                chunk = items[i:i + _BATCH]
                resp = await client.post(url, json={"texts": chunk, **what, "mode": mode,
                                                    "score_threshold": score_threshold})
                resp.raise_for_status()
                body = resp.json()
                masked = body.get("texts")
                if not isinstance(masked, list) or len(masked) != len(chunk):
                    raise PrivacyUnavailable(f"Presidio returned {len(masked) if isinstance(masked, list) else 'no'} "
                                             f"texts for {len(chunk)}")
                out.extend(str(x) for x in masked)
                for k, v in (body.get("entity_counts") or {}).items():
                    totals[k] = totals.get(k, 0) + int(v)
    except Exception as e:
        if fail_closed:
            why = str(e) or type(e).__name__      # a timeout has no text: "could not be masked ()" said nothing
            logger.error(f"🔒 [PRIVACY_FAIL_CLOSED] masking failed at {url}: {why}")
            raise PrivacyUnavailable(why) from e
        logger.warning(f"⚠️ [PRIVACY_UNMASKED] masking failed at {url}, texts left unmasked: {e}")
        return items, {"_unmasked": len(items)}
    logger.info(f"🔒 [PRIVACY_MASKED] {len(items)} text(s) | {totals or 'no entities found'}")
    return out, totals


async def catalogue(base_url: Optional[str] = None) -> Dict[str, Any]:
    """What Presidio can mask: {entities: [{entity, label}], profiles: {name: [entity]}, default}."""
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(f"{base_url or presidio_base_url()}/profiles")
            resp.raise_for_status()
            return resp.json()
    except Exception as e:
        raise PrivacyUnavailable(str(e)) from e


async def mask_data(value: Any, **options) -> Tuple[Any, Dict[str, int]]:
    """mask_texts for nested data: every string value is masked on its own, so the structure survives. Keys and
    numbers are left as they are."""
    texts: List[str] = []

    def collect(v: Any) -> None:
        if isinstance(v, str):
            texts.append(v)
        elif isinstance(v, dict):
            for x in v.values():
                collect(x)
        elif isinstance(v, (list, tuple)):
            for x in v:
                collect(x)

    collect(value)
    masked, counts = await mask_texts(texts, **options)
    it = iter(masked)

    def rebuild(v: Any) -> Any:
        if isinstance(v, str):
            return next(it)
        if isinstance(v, dict):
            return {k: rebuild(x) for k, x in v.items()}
        if isinstance(v, (list, tuple)):
            return [rebuild(x) for x in v]
        return v

    return rebuild(value), counts


# --- model calls ----------------------------------------------------------------------------------------------------
_LLM_TIMEOUT_S = float(os.getenv("LLM_MASKING_TIMEOUT_S", "60"))
_LLM_RETRY_WAIT_S = 2.0
_SEEN_MAX = 256
_seen: "OrderedDict[str, str]" = OrderedDict()     # hash of a text → its masked copy: system prompts repeat


# (tenant, sessions) of the mission the running code works for, where nothing else says it
_WORKING_FOR: contextvars.ContextVar = contextvars.ContextVar("guardianhub_masking_for", default=None)


@contextmanager
def masking_for(tenant_id: Optional[str], *session_ids: Optional[str]):
    """Model calls made inside are masked as this mission's purpose says. Workers set it for every activity; a web
    request that asks a model about a mission sets it itself."""
    sessions = [str(s) for s in session_ids if s]
    token = _WORKING_FOR.set((str(tenant_id), sessions) if tenant_id and sessions else _WORKING_FOR.get())
    try:
        yield
    finally:
        _WORKING_FOR.reset(token)


def working_for() -> Optional[Tuple[str, List[str]]]:
    """(tenant, sessions) of the mission the running code works for; None when it works for none."""
    from guardianhub.agents import mission_usage, observability
    for ctx in (observability.MISSION.get(), mission_usage.COUNT_FOR.get()):
        if ctx and ctx.get("tenant_id") and ctx.get("session_id"):
            return str(ctx["tenant_id"]), [str(ctx["session_id"])]
    return _WORKING_FOR.get()


async def purpose_entities() -> Optional[List[str]]:
    """The kinds of data the current mission's purpose has masked; None when there is no mission or its purpose lists
    none. Raises PrivacyUnavailable when the mission can't be read: its purpose may ask for more than the default."""
    from guardianhub.agents import mission_ledger, mission_stop
    where = working_for()
    if not where or not mission_ledger.ledger_enabled():
        return None
    for session in where[1]:
        try:
            mission = await mission_stop.read_mission(where[0], session)
        except Exception as e:
            raise PrivacyUnavailable(f"what to mask for {session} could not be read ({type(e).__name__})") from e
        if mission:
            wanted = (mission.get("masking") or {}).get("entities")
            return None if wanted is None else [str(x) for x in wanted]
    return None


async def _what_to_mask() -> Dict[str, Any]:
    wanted = await purpose_entities()
    return {"profile": IDENTIFIERS} if wanted is None else {"entities": sorted(set(wanted))}


async def _retried(call):
    try:
        return await call()
    except PrivacyUnavailable:
        await asyncio.sleep(_LLM_RETRY_WAIT_S)
        return await call()


def llm_masking() -> str:
    mode = (os.getenv("LLM_MASKING") or "enforce").strip().lower()
    return mode if mode in ("enforce", "warn", "off") else "enforce"


async def mask_messages(messages: List[Any]) -> List[Any]:
    """The chat messages with the purpose's kinds of personal data masked. Raises PrivacyUnavailable when that cannot
    be done (after one retry), unless LLM_MASKING is "warn"."""
    mode = llm_masking()
    if mode == "off":
        return messages
    try:
        what = await _retried(_what_to_mask)
        return messages if what.get("entities") == [] else await _mask_messages(messages, what)
    except PrivacyUnavailable as e:
        if mode != "warn":
            raise
        logger.warning(f"⚠️ [LLM_UNMASKED] the model is called with unmasked text: {e}")
        return messages


async def mask_for_model(value: Any, entities: Optional[List[str]] = None) -> Any:
    """A tool's answer as a model may read it: every string masked, dictionary keys too (a table's totals are keyed by
    its headings, and a sheet without a header row has its first record there). `entities`: the purpose's list; None:
    the default identifiers; []: nothing. Raises PrivacyUnavailable as mask_messages does."""
    mode = llm_masking()
    if mode == "off" or entities == []:
        return value
    what = {"profile": IDENTIFIERS} if entities is None else {"entities": sorted(set(entities))}
    texts: "OrderedDict[str, None]" = OrderedDict()

    def walk(v: Any, fn) -> Any:
        if isinstance(v, str):
            return fn(v) if v else v
        if isinstance(v, dict):
            out: Dict[Any, Any] = {}
            for k, x in v.items():
                name = fn(k) if isinstance(k, str) and k else k
                n = 2
                while name in out:                       # two headings masked to the same tag: keep both values
                    name, n = f"{fn(k)} ({n})", n + 1
                out[name] = walk(x, fn)
            return out
        return [walk(x, fn) for x in v] if isinstance(v, (list, tuple)) else v

    def note(text: str) -> str:
        texts.setdefault(text)
        return text

    walk(value, note)
    if not texts:
        return value
    try:
        done, _ = await _retried(lambda: mask_texts(list(texts), timeout_s=_LLM_TIMEOUT_S, **what))
    except PrivacyUnavailable as e:
        if mode != "warn":
            raise
        logger.warning(f"⚠️ [LLM_UNMASKED] a tool's answer reaches the model unmasked: {e}")
        return value
    masked = dict(zip(texts, done))
    return walk(value, masked.__getitem__)


async def _mask_messages(messages: List[Any], what: Dict[str, Any]) -> List[Any]:
    texts: "OrderedDict[str, str]" = OrderedDict()

    def key(text: str) -> str:
        return hashlib.sha256(f"{what}\n{text}".encode("utf-8", "replace")).hexdigest()

    def each(fn) -> List[Any]:
        out = []
        for m in messages:
            content = m.get("content") if isinstance(m, dict) else None
            if isinstance(content, str) and content:
                m = {**m, "content": fn(content)}
            elif isinstance(content, list):
                m = {**m, "content": [{**p, "text": fn(p["text"])} if isinstance(p, dict) and isinstance(p.get("text"), str)
                                      else p for p in content]}
            out.append(m)
        return out

    each(lambda t: texts.setdefault(key(t), t))
    masked = {k: _seen[k] for k in texts if k in _seen}
    todo = [k for k in texts if k not in masked]
    if todo:
        done, _ = await _retried(lambda: mask_texts([texts[k] for k in todo], timeout_s=_LLM_TIMEOUT_S, **what))
        for k, text in zip(todo, done):
            masked[k] = _seen[k] = text
            _seen.move_to_end(k)
        while len(_seen) > _SEEN_MAX:
            _seen.popitem(last=False)
    return each(lambda t: masked[key(t)])
