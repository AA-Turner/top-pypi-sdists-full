"""TypeSafe AI (Jev) — the first backend of the typed-decision interface.

Provider file (Rule 2): everything TypeSafe-specific — URL, auth header,
request/response shape, status codes — lives here and nowhere else. Callers
see only :mod:`agntspace.llm.decisions`.

API (docs.typesafe.ai/api, read 2026-09-21): ``POST {base}/v1/systemone``,
``Authorization: Bearer <key>``, body ``{model, state, questions}``; each
answer is ``{type, noul}`` / ``{type, choice, probabilities, confidence}`` /
``{type, score, legend, probabilities, confidence}``; 401 bad key, 422
validation, 429 rate limit, 529 overloaded.

Plain ``httpx`` rather than their SDK: httpx is already a dependency, and
adding a vendor SDK to the wheel would open a Rule 6 licence question for
~60 lines of HTTP.

Privacy: this sends ``state`` to a third party in the US. Nothing in the
product calls it yet; each future call site must go through a per-subsystem
data policy before any user content reaches it.
"""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Any

import httpx

from agntspace.llm.decisions import (
    DecisionAnswer,
    DecisionError,
    DecisionQuestion,
    DecisionResult,
)

log = logging.getLogger(__name__)

# arch:deterministic — vendor endpoint + model id, infrastructure not strategy.
DEFAULT_BASE_URL = "https://api.typesafe.ai"
# A pinned version, never the `jev-latest` alias: the alias moved from 1.13 to
# 1.14 on 2026-10-22 under thresholds measured on 1.13, and nothing noticed.
# Moving the pin is a change with a comparison behind it
# (scripts/dev/decision_bakeoff_news.py --new-model).
DEFAULT_MODEL = "jev-1.14.0"
_ENDPOINT = "/v1/systemone"

# Retry only what the vendor says to retry (429 rate limit, 529 overloaded)
# plus a bare 5xx; everything else is an answer, not a transient.
_RETRY_STATUSES = frozenset({429, 500, 502, 503, 504, 529})


class TypeSafeProvider:
    """Async client for Jev. One instance per key; cheap to construct."""

    name = "typesafe"

    def __init__(
        self,
        api_key: str,
        *,
        model: str = DEFAULT_MODEL,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = 30.0,
        max_retries: int = 3,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        if not str(api_key or "").strip():
            raise DecisionError("not_configured", "no TypeSafe API key")
        self._api_key = api_key.strip()
        self.model = model or DEFAULT_MODEL
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout
        self._max_retries = max(0, max_retries)
        self._transport = transport  # tests inject httpx.MockTransport

    def _payload(
        self,
        state: str | dict[str, Any] | list[Any],
        questions: dict[str, DecisionQuestion],
    ) -> dict[str, Any]:
        if not questions:
            raise DecisionError("invalid_request", "no questions")
        out: dict[str, Any] = {}
        for qid, q in questions.items():
            spec: dict[str, Any] = {"type": q.type, "instructions": q.instructions}
            if q.criteria is not None:
                spec["criteria"] = q.criteria
            out[qid] = spec
        return {"model": self.model, "state": state, "questions": out}

    async def decide(
        self,
        state: str | dict[str, Any] | list[Any],
        questions: dict[str, DecisionQuestion],
    ) -> DecisionResult:
        payload = self._payload(state, questions)
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }
        started = time.perf_counter()
        attempt = 0
        async with httpx.AsyncClient(
            base_url=self._base_url, timeout=self._timeout, transport=self._transport,
        ) as client:
            while True:
                try:
                    resp = await client.post(_ENDPOINT, json=payload, headers=headers)
                except httpx.TimeoutException as exc:
                    raise DecisionError("timeout", f"no answer within {self._timeout:.0f}s") from exc
                except httpx.HTTPError as exc:
                    raise DecisionError("unreachable", type(exc).__name__) from exc

                if resp.status_code in _RETRY_STATUSES and attempt < self._max_retries:
                    delay = _retry_delay(resp, attempt)
                    attempt += 1
                    log.info(
                        "typesafe: HTTP %s, retry %d/%d in %.1fs",
                        resp.status_code, attempt, self._max_retries, delay,
                    )
                    await asyncio.sleep(delay)
                    continue
                break

        latency_ms = int((time.perf_counter() - started) * 1000)
        _raise_for_status(resp)
        try:
            body = resp.json()
        except ValueError as exc:
            raise DecisionError("malformed_response", "body is not JSON") from exc
        return _parse(body, questions, provider=self.name, fallback_model=self.model,
                      latency_ms=latency_ms)


def _retry_delay(resp: httpx.Response, attempt: int) -> float:
    """Honour ``Retry-After`` when the vendor sends one; else 0.5·2^n, capped."""
    header = resp.headers.get("retry-after", "")
    try:
        return min(float(header), 10.0)
    except ValueError:
        return min(0.5 * (2 ** attempt), 8.0)


def _detail(resp: httpx.Response) -> str:
    try:
        body = resp.json()
    except ValueError:
        return resp.text[:200]
    if isinstance(body, dict):
        for key in ("detail", "error", "message"):
            val = body.get(key)
            if isinstance(val, str):
                return val[:200]
            if isinstance(val, dict) and isinstance(val.get("message"), str):
                return val["message"][:200]
        return str(body)[:200]
    return str(body)[:200]


def _raise_for_status(resp: httpx.Response) -> None:
    code = resp.status_code
    if 200 <= code < 300:
        return
    if code in (401, 403):
        raise DecisionError("unauthorized", f"HTTP {code}: the key was rejected")
    if code in (400, 404, 422):
        raise DecisionError("invalid_request", f"HTTP {code}: {_detail(resp)}")
    if code == 429:
        raise DecisionError("rate_limited", "HTTP 429 after retries")
    raise DecisionError("overloaded", f"HTTP {code} after retries")


def _num(value: Any, where: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise DecisionError("malformed_response", f"{where} is not a number")
    return float(value)


def _probs(value: Any, where: str) -> dict[str, float]:
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise DecisionError("malformed_response", f"{where} is not a map")
    return {str(k): _num(v, f"{where}[{k}]") for k, v in value.items()}


def _parse(
    body: Any,
    questions: dict[str, DecisionQuestion],
    *,
    provider: str,
    fallback_model: str,
    latency_ms: int,
) -> DecisionResult:
    """Strict: every asked question must come back, in its asked type, and a
    choice must be one of the options that were offered. Anything else is a
    ``malformed_response`` — never a partially-filled result."""
    if not isinstance(body, dict) or not isinstance(body.get("answers"), dict):
        raise DecisionError("malformed_response", "no `answers` map")
    raw_answers: dict[str, Any] = body["answers"]
    answers: dict[str, DecisionAnswer] = {}
    for qid, q in questions.items():
        raw = raw_answers.get(qid)
        if not isinstance(raw, dict):
            raise DecisionError("malformed_response", f"no answer for {qid!r}")
        if raw.get("type", q.type) != q.type:
            raise DecisionError(
                "malformed_response", f"{qid!r} answered as {raw.get('type')!r}, asked {q.type!r}",
            )
        if q.type == "noul":
            p = _num(raw.get("noul"), f"{qid}.noul")
            answers[qid] = DecisionAnswer(type="noul", probability=p)
        elif q.type == "choice":
            picked = raw.get("choice")
            if not isinstance(picked, str) or picked not in (q.criteria or {}):
                raise DecisionError("malformed_response", f"{qid!r} chose an option that was not offered")
            conf = raw.get("confidence")
            answers[qid] = DecisionAnswer(
                type="choice",
                choice=picked,
                probabilities=_probs(raw.get("probabilities"), f"{qid}.probabilities"),
                confidence=None if conf is None else _num(conf, f"{qid}.confidence"),
            )
        else:  # score
            conf = raw.get("confidence")
            answers[qid] = DecisionAnswer(
                type="score",
                score=_num(raw.get("score"), f"{qid}.score"),
                probabilities=_probs(raw.get("probabilities"), f"{qid}.probabilities"),
                confidence=None if conf is None else _num(conf, f"{qid}.confidence"),
            )

    usage = body.get("usage") if isinstance(body.get("usage"), dict) else {}
    return DecisionResult(
        answers=answers,
        provider=provider,
        model=str(body.get("model") or fallback_model),
        latency_ms=latency_ms,
        input_tokens=usage.get("input_tokens") if isinstance(usage.get("input_tokens"), int) else None,
        output_tokens=usage.get("output_tokens") if isinstance(usage.get("output_tokens"), int) else None,
    )


__all__ = ["DEFAULT_BASE_URL", "DEFAULT_MODEL", "TypeSafeProvider"]
