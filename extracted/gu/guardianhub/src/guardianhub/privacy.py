"""
Personal-data masking through the platform's Presidio service.

    from guardianhub.privacy import mask_texts, PrivacyUnavailable

    masked, counts = await mask_texts(["Hi, I'm Priya (+91 98100 12345)"], ["PERSON", "PHONE_NUMBER"])
    # → ["Hi, I'm <PERSON> (<PHONE_NUMBER>)"], {"PERSON": 1, "PHONE_NUMBER": 1}

Used at the boundary where a pipeline is about to store text (a sentinel adapter's processor, before its records
go to a result set), switched on per sentinel by the spec's "privacy" block:

    "privacy": {"mask_pii": true, "entities": [...], "fail_closed": true}

mode "replace_with_entity" (default) replaces each match with its type tag, which is what ML training needs;
"mask" keeps Presidio's partial masks. With fail_closed (default) an unreachable or failing Presidio raises
PrivacyUnavailable, so the caller stores nothing rather than unmasked text.
"""
import os
from typing import Any, Dict, Iterable, List, Optional, Tuple

import httpx

from guardianhub import get_logger
from guardianhub.config.settings import settings

logger = get_logger(__name__)

DEFAULT_ENTITIES = ["PERSON", "EMAIL_ADDRESS", "PHONE_NUMBER", "IN_PAN", "IN_AADHAAR", "CREDIT_CARD",
                    "IBAN_CODE", "LOCATION"]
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
        "mask_pii": bool(p.get("mask_pii", False)),
        "entities": list(p.get("entities") or DEFAULT_ENTITIES),
        "fail_closed": bool(p.get("fail_closed", True)),
        "mode": p.get("mode") or "replace_with_entity",
        "score_threshold": p.get("score_threshold"),
    }


async def mask_texts(texts: Iterable[str], entities: Optional[List[str]] = None, *,
                     mode: str = "replace_with_entity", fail_closed: bool = True,
                     score_threshold: Optional[float] = None,
                     base_url: Optional[str] = None) -> Tuple[List[str], Dict[str, int]]:
    """Masked copies of texts (same order) and the entity counts found. On failure: raises PrivacyUnavailable
    when fail_closed, else logs and returns the texts unchanged with counts {"_unmasked": n}."""
    items = ["" if t is None else str(t) for t in texts]
    if not items:
        return [], {}
    url = f"{base_url or presidio_base_url()}/anonymize/batch"
    ents = list(entities or DEFAULT_ENTITIES)
    out: List[str] = []
    totals: Dict[str, int] = {}
    try:
        async with httpx.AsyncClient(timeout=_TIMEOUT_S) as client:
            for i in range(0, len(items), _BATCH):
                chunk = items[i:i + _BATCH]
                resp = await client.post(url, json={"texts": chunk, "entities": ents, "mode": mode,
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
            logger.error(f"🔒 [PRIVACY_FAIL_CLOSED] masking failed at {url}: {e}")
            raise PrivacyUnavailable(str(e)) from e
        logger.warning(f"⚠️ [PRIVACY_UNMASKED] masking failed at {url}, texts left unmasked: {e}")
        return items, {"_unmasked": len(items)}
    logger.info(f"🔒 [PRIVACY_MASKED] {len(items)} text(s) | {totals or 'no entities found'}")
    return out, totals
