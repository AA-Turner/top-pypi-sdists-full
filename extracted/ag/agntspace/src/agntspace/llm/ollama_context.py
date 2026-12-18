"""How much context a local Ollama call asks for, and whether it fits the GPU.

Ollama sizes the KV cache from ``num_ctx``. When weights plus KV cache do
not fit in GPU memory, Ollama puts the rest on the CPU and prompt reading
slows from thousands of tokens per second to tens.

Measured 2026-12-15 on an RTX 5080 Laptop GPU (16 GB) with qwen2.5:14b:
an 8,372-token chat prompt was sent with ``num_ctx`` 32,768. The estimate
counted three characters per token; qwen's tokenizer gives 4.24 on English
prose and 4.71 on tool schemas. Weights (8.1 GiB) plus a 6 GiB KV cache did
not fit, prompt reading ran at 40-70 tokens per second, and the reply came
after seven minutes. At 16,384 the same model fits and the prompt reads in
seconds.

Two rules follow, both parameterised from ``models.yaml -> ollama.context``:

* Estimate prompt tokens with measured ratios. Text outside ASCII (accented
  letters, CJK, Cyrillic) counts at its own, lower ratio, so a prompt in
  another language is never under-counted (Ollama truncates an
  under-sized context from the front).
* Never ask for a context that does not fit the GPU when the prompt fits a
  smaller one that does. The reply room shrinks; the prompt is never cut.

Everything here is a pure function except :func:`probe_fit_ceiling`, which
reads Ollama's model metadata and the GPU size once per model and caches the
answer.
"""

from __future__ import annotations

import asyncio
import logging
import time
from collections.abc import Awaitable, Callable, Iterable, Sequence
from dataclasses import dataclass

log = logging.getLogger(__name__)

_MIB = 1024 * 1024


@dataclass(frozen=True)
class ContextPolicy:
    """Strategy for local context sizing (``models.yaml -> ollama.context``)."""

    chars_per_token: float = 4.0
    chars_per_token_other_scripts: float = 1.0
    gpu_fit: bool = True
    headroom_mb: int = 2048
    min_reply_tokens: int = 1024


DEFAULT_POLICY = ContextPolicy()


def load_context_policy(block: object) -> ContextPolicy:
    """Build a policy from the YAML block; any bad value keeps its default."""
    if not isinstance(block, dict):
        return DEFAULT_POLICY

    def _num(key: str, default: float, *, minimum: float) -> float:
        value = block.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return default
        return float(value) if value >= minimum else default

    fit = block.get("gpu_fit")
    fit_block = fit if isinstance(fit, dict) else {}
    enabled = fit_block.get("enabled", DEFAULT_POLICY.gpu_fit)
    headroom = fit_block.get("headroom_mb", DEFAULT_POLICY.headroom_mb)
    min_reply = fit_block.get("min_reply_tokens", DEFAULT_POLICY.min_reply_tokens)
    return ContextPolicy(
        chars_per_token=_num("chars_per_token", DEFAULT_POLICY.chars_per_token, minimum=0.5),
        chars_per_token_other_scripts=_num(
            "chars_per_token_other_scripts",
            DEFAULT_POLICY.chars_per_token_other_scripts,
            minimum=0.25,
        ),
        gpu_fit=enabled if isinstance(enabled, bool) else DEFAULT_POLICY.gpu_fit,
        headroom_mb=(
            int(headroom)
            if isinstance(headroom, int) and not isinstance(headroom, bool) and headroom >= 0
            else DEFAULT_POLICY.headroom_mb
        ),
        min_reply_tokens=(
            int(min_reply)
            if isinstance(min_reply, int) and not isinstance(min_reply, bool) and min_reply > 0
            else DEFAULT_POLICY.min_reply_tokens
        ),
    )


def estimate_text_tokens(text: str, policy: ContextPolicy = DEFAULT_POLICY) -> int:
    """Tokens ``text`` will take, counting ASCII and other characters apart."""
    if not text:
        return 0
    other = sum(1 for ch in text if ord(ch) > 127)
    ascii_chars = len(text) - other
    tokens = ascii_chars / policy.chars_per_token + other / policy.chars_per_token_other_scripts
    return int(tokens) + 1


def kv_bytes_per_token(model_info: object) -> int | None:
    """KV-cache bytes per token of context, from Ollama's ``model_info``.

    ``layers x kv_heads x (key_dim + value_dim) x 2 bytes`` (f16 cache, the
    Ollama default). For qwen2.5:14b: 48 x 8 x 256 x 2 = 196,608 bytes, so
    32,768 tokens cost 6 GiB, which is what Ollama's own load log reports.
    ``None`` when the metadata lacks a field.
    """
    if not isinstance(model_info, dict):
        return None
    arch = model_info.get("general.architecture")
    if not isinstance(arch, str) or not arch:
        return None

    def _int(key: str) -> int | None:
        value = model_info.get(f"{arch}.{key}")
        return value if isinstance(value, int) and not isinstance(value, bool) and value > 0 else None

    layers = _int("block_count")
    heads = _int("attention.head_count")
    kv_heads = _int("attention.head_count_kv") or heads
    key_dim = _int("attention.key_length")
    value_dim = _int("attention.value_length")
    if not (key_dim and value_dim):
        embedding = _int("embedding_length")
        if embedding and heads:
            key_dim = key_dim or embedding // heads
            value_dim = value_dim or embedding // heads
    if not (layers and kv_heads and key_dim and value_dim):
        return None
    return layers * kv_heads * (key_dim + value_dim) * 2


def fit_ceiling(
    *,
    weights_bytes: int,
    kv_per_token: int,
    gpu_total_mb: int,
    headroom_mb: int,
    buckets: Sequence[int],
) -> int | None:
    """Largest context bucket whose weights + KV cache fit the GPU.

    ``None`` when not even the smallest bucket fits: the model runs partly on
    the CPU at any context, so capping would only cut the reply room.
    """
    budget = gpu_total_mb * _MIB - headroom_mb * _MIB - weights_bytes
    fitting = [b for b in buckets if b * kv_per_token <= budget]
    return max(fitting) if fitting else None


@dataclass(frozen=True)
class ContextChoice:
    num_ctx: int
    capped: bool = False
    spills: bool = False


def choose_num_ctx(
    *,
    prompt_tokens: int,
    max_tokens: int,
    reserve: int,
    snap: Callable[[int], int],
    ceiling: int | None,
    policy: ContextPolicy = DEFAULT_POLICY,
) -> ContextChoice:
    """The context to request for one call.

    ``snap`` rounds a token count up to a stable bucket. With a ceiling, a
    bucket above it is replaced by the ceiling when the prompt plus a minimum
    reply still fits there. When the prompt alone does not fit, the larger
    bucket stands: a slow answer beats a cut prompt.
    """
    wanted = snap(prompt_tokens + max_tokens + reserve)
    if ceiling is None or wanted <= ceiling:
        return ContextChoice(wanted)
    minimum = prompt_tokens + min(max_tokens, policy.min_reply_tokens) + reserve
    if minimum <= ceiling:
        return ContextChoice(ceiling, capped=True)
    return ContextChoice(wanted, spills=True)


# ── probe: what fits on this machine, per model ────────────────────────────

_FIT_CACHE: dict[str, tuple[int | None, float]] = {}
_FAILURE_TTL_S = 300.0


def reset_fit_cache() -> None:
    _FIT_CACHE.clear()


async def probe_fit_ceiling(
    model: str,
    *,
    api_base: str,
    policy: ContextPolicy,
    buckets: Iterable[int],
    gpu_total_mb: Callable[[], int | None],
    fetch_json: Callable[[str, str, dict | None], Awaitable[object]] | None = None,
) -> int | None:
    """The largest bucket ``model`` can use without leaving the GPU.

    ``model`` is the bare Ollama name (``qwen2.5:14b``). A known answer is
    cached for the life of the process. A failed probe (no NVIDIA GPU, Ollama
    unreachable, unknown architecture) returns ``None``, which leaves the
    context uncapped, and is retried after five minutes.
    """
    if not policy.gpu_fit or not model:
        return None
    now = time.monotonic()
    cached = _FIT_CACHE.get(model)
    if cached is not None:
        value, expires = cached
        if expires == 0.0 or now < expires:
            return value
    fetch = fetch_json or _fetch_json
    ceiling: int | None = None
    known = False
    try:
        total_mb = await asyncio.to_thread(gpu_total_mb)
        if total_mb:
            show = await fetch(api_base, "/api/show", {"model": model})
            tags = await fetch(api_base, "/api/tags", None)
            per_token = kv_bytes_per_token(show.get("model_info") if isinstance(show, dict) else None)
            weights = _model_size(tags, model)
            if per_token and weights:
                ceiling = fit_ceiling(
                    weights_bytes=weights,
                    kv_per_token=per_token,
                    gpu_total_mb=total_mb,
                    headroom_mb=policy.headroom_mb,
                    buckets=list(buckets),
                )
                known = True
                log.info(
                    "local context: %s fits the GPU up to %s tokens "
                    "(weights %d MiB, %d bytes per context token, GPU %d MiB)",
                    model, ceiling, weights // _MIB, per_token, total_mb,
                )
    except Exception:
        log.debug("local context fit probe failed for %s", model, exc_info=True)
    _FIT_CACHE[model] = (ceiling, 0.0 if known else now + _FAILURE_TTL_S)
    return ceiling


def _model_size(tags: object, model: str) -> int | None:
    if not isinstance(tags, dict):
        return None
    for row in tags.get("models") or []:
        if not isinstance(row, dict):
            continue
        if model in (row.get("name"), row.get("model")):
            size = row.get("size")
            return size if isinstance(size, int) and size > 0 else None
    return None


async def _fetch_json(api_base: str, path: str, body: dict | None) -> object:
    import httpx

    url = api_base.rstrip("/") + path
    async with httpx.AsyncClient(timeout=5.0) as client:
        if body is None:
            resp = await client.get(url)
        else:
            resp = await client.post(url, json=body)
        resp.raise_for_status()
        return resp.json()
