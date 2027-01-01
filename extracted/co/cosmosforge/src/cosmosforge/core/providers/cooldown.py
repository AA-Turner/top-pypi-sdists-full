"""Share a short rate-limit cooldown across review processes on one host."""
import fcntl
import logging
import os
import random
import re
import time
from pathlib import Path

_LIMIT = re.compile(r"ApiRateLimitError|too many requests|\brate[ _-]?limit(?:ed|error)?\b|"
                    r'concurrency_limit_exceeded|request rejected\s*\(429\)|"api_error_status"\s*:\s*429\b|'
                    r"(?:HTTP(?:/\d(?:\.\d)?)?|status(?:_code)?|error(?: code)?|code)[: =]+429\b", re.IGNORECASE)
_AFTER = re.compile(r"""retry-after["']?\s*[:=]\s*["']?(\d{1,9})\b""", re.IGNORECASE)
_log = logging.getLogger(__name__)


def _marker(model):
    from .deepseek import provider

    root = os.environ.get("COSMOSFORGE_ROOT")
    if root and re.fullmatch(r"[A-Za-z0-9_.-]+", model):
        return Path(root) / "model-cooldown" / f"{provider(model)}-{model}"


def infrastructure_error(details):
    return any(marker in details.lower() for marker in (
        "docker build", "image build", "image pull", "failed to pull",
        "pod scheduling", "insufficient cpu", "insufficient memory",
    ))


def rate_limited(details):
    return bool(_LIMIT.search(details)) and not infrastructure_error(details)


def observe(model, result, *, default_delay=20):
    if result.status != "error" or (path := _marker(model)) is None:
        return
    details = "\n".join(result.details)
    if not rate_limited(details):
        return
    retry_after = _AFTER.search(details)
    delay = min(120, max(5, int(retry_after[1]) if retry_after else default_delay))
    try:
        path.parent.mkdir(exist_ok=True)
        with path.open("a+") as stream:
            fcntl.flock(stream, fcntl.LOCK_EX)
            stream.seek(0)
            end = max(float(stream.read() or 0), time.time() + delay)
            stream.seek(0)
            stream.truncate()
            stream.write(str(end))
    except (OSError, ValueError):
        _log.warning("Unable to save review rate limit cooldown for %s", model)


def remaining(model):
    if (path := _marker(model)) is None:
        return 0
    try:
        with path.open() as stream:
            fcntl.flock(stream, fcntl.LOCK_SH)
            return max(0, min(120, float(stream.read() or 0) - time.time()))
    except (OSError, ValueError):
        return 0


def wait(model):
    if delay := remaining(model):
        time.sleep(delay + random.uniform(0, 5))
