"""Load the local model before asking it anything, and give a streamed reply
a first-response deadline that fits the prompt.

Measured 2026-12-21 on the owner's PC (RTX 5080 Laptop GPU, 16 GB; 61.6 GB
RAM with 474 MB free): a chat turn on ``qwen2.5:14b`` sent its tool round
while the model was not loaded. Ollama loaded it in 80 seconds, fully on the
GPU, and then never answered that request. Nothing was logged until
AgntSpace's flat 600-second local timeout ended it. The identical retry, sent
to the now-loaded model, read the prompt and called the tool in 94 seconds.
Ten of the turn's twelve minutes were spent waiting on a request that had
stopped.

Two rules follow, both parameterised from ``models.yaml -> ollama.readiness``:

* **Loading is its own step.** Before a call, :func:`ensure_loaded` asks
  Ollama which models are resident (``/api/ps``). When the model is missing,
  or resident with another context size, a request with no prompt loads it
  (``/api/generate``), bounded by ``load_timeout_seconds``. The real request
  then goes to a loaded model, the state the successful retry was in.
* **A streamed reply's first token has a deadline that fits the prompt.**
  Once the model is loaded, the wait before the first token is prompt
  reading. :func:`first_response_timeout` allows a fixed base plus the
  estimated prompt tokens at a deliberately slow reading rate, one rate for a
  model that fits the GPU and a slower one when it does not (or when the fit
  is unknown). The result never exceeds the flat local budget, so no call
  waits longer than before.

Ollama being unreachable, a model that is not installed, or a ``/api/ps``
without the fields this module reads are left to the real call, which
reports them with its own specific reason. Only a load that does not finish
in time raises here.
"""

from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable
from dataclasses import dataclass

log = logging.getLogger(__name__)


class LocalModelLoadTimeout(Exception):
    """Ollama did not finish loading the model within the load deadline."""

    def __init__(self, model: str, seconds: float) -> None:
        self.model = model
        self.seconds = seconds
        super().__init__(f"{model} did not finish loading within {seconds:.0f} seconds")


@dataclass(frozen=True)
class ReadinessPolicy:
    """How long a local model may take to load and to start answering."""

    enabled: bool = True
    load_timeout_s: float = 300.0
    first_response_base_s: float = 60.0
    prompt_rate_gpu: float = 40.0
    prompt_rate_cpu: float = 10.0


DEFAULT_READINESS = ReadinessPolicy()


def load_readiness_policy(block: object) -> ReadinessPolicy:
    """Build a policy from ``ollama.readiness``; any bad value keeps its default."""
    if not isinstance(block, dict):
        return DEFAULT_READINESS

    def _positive(source: dict, key: str, default: float) -> float:
        value = source.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
            return default
        return float(value)

    first = block.get("first_response")
    first_block = first if isinstance(first, dict) else {}
    enabled = block.get("enabled", DEFAULT_READINESS.enabled)
    return ReadinessPolicy(
        enabled=enabled if isinstance(enabled, bool) else DEFAULT_READINESS.enabled,
        load_timeout_s=_positive(block, "load_timeout_seconds", DEFAULT_READINESS.load_timeout_s),
        first_response_base_s=_positive(
            first_block, "base_seconds", DEFAULT_READINESS.first_response_base_s
        ),
        prompt_rate_gpu=_positive(
            first_block, "prompt_tokens_per_second_gpu", DEFAULT_READINESS.prompt_rate_gpu
        ),
        prompt_rate_cpu=_positive(
            first_block, "prompt_tokens_per_second_cpu", DEFAULT_READINESS.prompt_rate_cpu
        ),
    )


def first_response_timeout(
    prompt_tokens: int,
    *,
    fits_gpu: bool,
    policy: ReadinessPolicy,
    cap: float,
) -> float:
    """Seconds to wait for a streamed reply's first token, at most ``cap``.

    ``fits_gpu`` is False when the model runs partly on the CPU or when the
    fit could not be measured; the slower rate then applies.
    """
    rate = policy.prompt_rate_gpu if fits_gpu else policy.prompt_rate_cpu
    budget = policy.first_response_base_s + max(prompt_tokens, 0) / rate
    return min(budget, cap)


def _resident(ps: object, model: str) -> tuple[bool, int | None]:
    """Whether ``model`` is resident, and the context it was loaded with."""
    models = ps.get("models") if isinstance(ps, dict) else None
    for entry in models if isinstance(models, list) else []:
        if not isinstance(entry, dict):
            continue
        if model not in (entry.get("name"), entry.get("model")):
            continue
        ctx = entry.get("context_length")
        return True, ctx if isinstance(ctx, int) and not isinstance(ctx, bool) else None
    return False, None


async def ensure_loaded(
    model: str,
    *,
    api_base: str,
    num_ctx: int,
    keep_alive: str | int,
    timeout_s: float,
    fetch_json: Callable[[str, str, dict | None, float], Awaitable[object]] | None = None,
) -> str:
    """Load ``model`` with ``num_ctx`` unless Ollama already holds it so.

    ``model`` is the bare Ollama name (``qwen2.5:14b``). Returns ``"resident"``
    when nothing had to be done, ``"loaded"`` after a load, and ``"skipped"``
    when Ollama could not be asked (the real call then reports why). Raises
    :class:`LocalModelLoadTimeout` when the load does not finish in time.
    """
    import httpx

    fetch = fetch_json or _fetch_json
    try:
        ps = await fetch(api_base, "/api/ps", None, 10.0)
    except Exception:  # noqa: BLE001 - unreachable Ollama is reported by the real call
        log.debug("local readiness: /api/ps failed for %s", model, exc_info=True)
        return "skipped"
    resident, ctx = _resident(ps, model)
    if resident and (ctx is None or ctx == num_ctx):
        return "resident"
    body = {
        "model": model,
        "stream": False,
        "keep_alive": keep_alive,
        "options": {"num_ctx": num_ctx},
    }
    try:
        await fetch(api_base, "/api/generate", body, timeout_s)
    except httpx.TimeoutException as exc:
        raise LocalModelLoadTimeout(model, timeout_s) from exc
    except Exception:  # noqa: BLE001 - a missing model or an HTTP error is reported by the real call
        log.debug("local readiness: load request failed for %s", model, exc_info=True)
        return "skipped"
    log.info(
        "local readiness: loaded %s with context %d before the request",
        model, num_ctx,
    )
    return "loaded"


async def _fetch_json(api_base: str, path: str, body: dict | None, timeout_s: float) -> object:
    import httpx

    url = api_base.rstrip("/") + path
    async with httpx.AsyncClient(timeout=timeout_s) as client:
        if body is None:
            resp = await client.get(url)
        else:
            resp = await client.post(url, json=body)
        resp.raise_for_status()
        return resp.json()
