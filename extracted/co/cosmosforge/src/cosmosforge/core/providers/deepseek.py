"""Resolve the service's DeepSeek route once per Harbor check or rollout."""

import os
import re
from dataclasses import dataclass
from urllib.parse import urlsplit

from . import cooldown, deepseek_config
from .channels import unavailable

PRIMARY = "deepseek-flash"
BACKUP = "DeepSeek-V4.1-Flash-1017"
LEGACY_ROLLOUT = "DeepSeek-V4.1-Flash-1214"
ROLLOUT = "DeepSeek-V4.1-Flash-1214-YC"
BACKUP_KEY = "BINGXING_DEEPSEEK_API_KEY"
OFFICIAL_KEY = "DEEPSEEK_API_KEY"
FLASH_MODELS = {PRIMARY, BACKUP, LEGACY_ROLLOUT, ROLLOUT}
MESSAGES_MODELS = {PRIMARY, ROLLOUT}


def messages_settings(model):
    if model == PRIMARY:
        return OFFICIAL_KEY, "https://api.deepseek.com/anthropic/v1"
    if model == ROLLOUT:
        return BACKUP_KEY, backup_base()
    raise ValueError("Unsupported DeepSeek Messages model")


def configured_model(model, workload):
    if model not in FLASH_MODELS or not (
            os.environ.get("COSMOSFORGE_DEEPSEEK_CONFIG") or os.environ.get("COSMOSFORGE_ROOT")):
        return None
    data = deepseek_config.load()
    if data is None:
        return None
    return PRIMARY if data[workload] == "deepseek" else ROLLOUT


def admission_model(model, workload):
    return configured_model(model, workload) or deployed_model(model)


@dataclass(frozen=True)
class Route:
    model: str
    fallback: str | None = None
    attempt: str | None = None

    def after(self, current, details):
        if self.fallback and current == self.model and cooldown.rate_limited(details):
            return self.fallback
        return current


def configured_route(model, workload, backend):
    """Allocate cloud attempts globally and keep legacy local routes fixed."""
    selected = configured_model(model, workload)
    if selected is None:
        return None
    other = ROLLOUT if selected == PRIMARY else PRIMARY
    if (os.environ.get("COSMOSFORGE_BINGXING_CONCURRENCY") and
            (attempt := os.environ.get("COSMOSFORGE_PROVIDER_ATTEMPT"))):
        from cosmosforge.server.queue.admission.providers import reserve

        available = []
        if _official_available(backend):
            available.append("deepseek")
        if backup_configured() and not unavailable(ROLLOUT, backend):
            available.append("bingxing")
        if not available:
            raise ValueError("No DeepSeek provider configured for this backend")
        return Route(reserve(attempt, provider(selected), available), attempt=attempt)
    if reason := unavailable(selected, backend):
        raise ValueError(reason)
    key = OFFICIAL_KEY if selected == PRIMARY else BACKUP_KEY
    if not os.environ.get(key, "").strip():
        raise ValueError(f"{key} is required for {selected}")
    if selected == ROLLOUT:
        backup_base()
    if workload == "review" and int(os.environ.get("COSMOSFORGE_REVIEW_RETRIES", "2")) == 0:
        return Route(selected)
    try:
        alternate = (_official_available(backend) if other == PRIMARY
                     else backup_configured() and not unavailable(ROLLOUT, backend))
    except (OSError, ValueError):
        alternate = False
    if not alternate:
        return Route(selected)
    if cooldown.remaining(selected) and not cooldown.remaining(other):
        return Route(other)
    return Route(selected, other)


def deployed_model(model):
    """Resolve legacy submissions when the service pins the dated Flash release."""
    if model == LEGACY_ROLLOUT:
        return ROLLOUT
    if os.environ.get("COSMOSFORGE_PIN_FLASH_1214") == "1" and model in {PRIMARY, BACKUP}:
        return ROLLOUT
    return model


def backup_base():
    base = os.environ.get("COSMOSFORGE_BINGXING_DEEPSEEK_BASE_URL", "").rstrip("/")
    parsed = urlsplit(base)
    if (parsed.scheme not in {"http", "https"} or not parsed.hostname
            or parsed.username or parsed.password or parsed.query or parsed.fragment):
        raise ValueError("COSMOSFORGE_BINGXING_DEEPSEEK_BASE_URL must be an HTTP(S) URL without credentials or query")
    return base if base.endswith("/v1") else base + "/v1"


def backup_configured():
    if not os.environ.get(BACKUP_KEY, "").strip():
        return False
    backup_base()
    return True


def review_primary():
    if deployed_model(PRIMARY) == ROLLOUT:
        return ROLLOUT
    preferred = os.environ.get("COSMOSFORGE_REVIEW_PROVIDER", "deepseek")
    if preferred not in {"deepseek", "bingxing"}:
        raise ValueError("COSMOSFORGE_REVIEW_PROVIDER must be deepseek or bingxing")
    if preferred == "bingxing":
        if not backup_configured():
            raise ValueError("BINGXING_DEEPSEEK_API_KEY is required for Bingxing-first reviews")
        return BACKUP
    return PRIMARY


def _official_available(backend):
    if not os.environ.get("DEEPSEEK_API_KEY", "").strip():
        return False
    try:
        return not unavailable(PRIMARY, backend)
    except (OSError, ValueError):
        # A broken channel declaration must not enable an unapproved route.
        return False


def review_route(model, harness, *, backend):
    if harness == "codex":
        route = configured_route(model, "review", backend)
        if route:
            return route.model, route
    return _legacy_initial(model, harness, backend), None


def initial_model(model, harness, *, backend="docker"):
    return review_route(model, harness, backend=backend)[0]


def _legacy_initial(model, harness, backend):
    """Resolve the public review model without changing rollout selection."""
    model = deployed_model(model)
    if (harness == "codex" and model == ROLLOUT and deployed_model(PRIMARY) == ROLLOUT
            and int(os.environ.get("COSMOSFORGE_REVIEW_RETRIES", "2")) > 0
            and cooldown.remaining(model) and not cooldown.remaining(PRIMARY)
            and _official_available(backend)):
        return PRIMARY
    return review_primary() if model == PRIMARY and harness == "codex" else model


def next_model(model, result, *, backend="docker"):
    """Switch on transient inference failures or an exhausted primary balance."""
    if result.status != "error" or model != review_primary():
        return model
    details = "\n".join(result.details).lower()
    if model == ROLLOUT:
        # Pinned reviews can leave 1214 on rate limits only. Never re-pin
        # an official retry or change the model used by a rollout.
        return PRIMARY if cooldown.rate_limited(details) and _official_available(backend) else model
    if cooldown.infrastructure_error(details):
        return model
    balance_exhausted = bool(re.search(
        r"(?:http|status|error|code)[^\n]{0,30}\b402\b[^\n]{0,100}\binsufficient balance\b",
        details,
    ))
    inference = balance_exhausted or any(marker in details for marker in (
        "high demand", "rate limit", "ratelimit", "too many requests",
        "service unavailable", "overloaded", "readtimeout", "connecttimeout",
        "connection reset", "connection refused", "connection error",
        "error sending request", "stream disconnected", "stream closed",
        "timed out", "timeout", "bad gateway", "gateway timeout",
    )) or bool(re.search(r"(?:http|status|error|code)[^\n]{0,30}\b(?:408|429|500|502|503|504|529)\b", details))
    # Infrastructure/build errors must not be mistaken for inference outages.
    agent = any(marker in details for marker in (
        "codex exec", "agent", "responses", "model", "high demand", "rate limit"))
    if not (inference and agent):
        return model
    if model == BACKUP:
        return PRIMARY if _official_available(backend) else model
    return BACKUP if backup_configured() else model


def finish_attempt(model, harness, result, *, backend, route=None):
    can_retry = harness == "codex" and int(os.environ.get("COSMOSFORGE_REVIEW_RETRIES", "2")) > 0
    if route and route.attempt:
        from cosmosforge.core.providers.health import classify
        from cosmosforge.server.queue.admission import providers

        fault = classify("\n".join(result.details)) if result.status == "error" else None
        if fault:
            providers.observe(model, fault, "\n".join(result.details))
        providers.release(route.attempt)
        return model
    following = model
    if can_retry and result.status == "error":
        following = (route.after(model, "\n".join(result.details)) if route
                     else next_model(model, result, backend=backend))
    # Give new reviews time to bypass a saturated endpoint. Keep the
    # usual short backoff when there is no usable alternate provider.
    bypass = following != model and (route is not None or model == ROLLOUT)
    cooldown.observe(model, result, default_delay=120 if bypass else 20)
    return following


def provider(model):
    return "bingxing" if model in {BACKUP, ROLLOUT} else "deepseek" if model == PRIMARY else model
