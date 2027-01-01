"""Provider usage facts, captured before protocol conversion, once per attempt."""

from copy import deepcopy

from model_proxy.types.protocol import LLMCallProtocol


TOKEN_FIELDS = ("input_tokens", "output_tokens", "total_tokens", "cache_read_input_tokens",
                "cache_write_input_tokens", "reasoning_output_tokens")


def _count(value):
    return value if type(value) is int and value >= 0 else None


def messages_input_tokens(raw):
    """Messages reports uncached, cache-read and cache-write inputs separately."""
    if not isinstance(raw, dict):
        return None
    incoming = _count(raw.get("input_tokens"))
    cached = _count(raw.get("cache_read_input_tokens", 0))
    written = _count(raw.get("cache_creation_input_tokens", 0))
    if incoming is None or cached is None or written is None:
        return None
    return incoming + cached + written


def _merge(target, incoming):
    for key, value in incoming.items():
        if value is None:
            target.setdefault(key, None)
            continue
        if isinstance(value, dict) and isinstance(target.get(key), dict):
            _merge(target[key], value)
        else:
            target[key] = deepcopy(value)


def normalize_usage(raw, protocol):
    """All input includes cache tokens; all output includes reasoning tokens.

    Cumulative stream snapshots replace counts, never add.
    Vendor-specific fields remain available in raw_usage for future reprocessing.
    """
    result = {}
    anthropic = protocol in {LLMCallProtocol.ANTHROPIC_MESSAGES, "messages"}
    incoming = _count(raw.get("input_tokens", raw.get("prompt_tokens")))
    outgoing = _count(raw.get("output_tokens", raw.get("completion_tokens")))
    details = raw.get("input_tokens_details", raw.get("prompt_tokens_details")) or {}
    output_details = raw.get("output_tokens_details", raw.get("completion_tokens_details")) or {}
    cached = _count(raw.get("cache_read_input_tokens",
                            raw.get("prompt_cache_hit_tokens", details.get("cached_tokens"))))
    written = _count(raw.get("cache_creation_input_tokens", details.get("cache_write_tokens")))
    reasoning = _count(output_details.get("reasoning_tokens"))
    if anthropic and incoming is not None:
        incoming = messages_input_tokens(raw)
    if cached is not None and incoming is not None and cached > incoming:
        cached = None
    if written is not None and incoming is not None and written + (cached or 0) > incoming:
        written = None
    if reasoning is not None and outgoing is not None and reasoning > outgoing:
        reasoning = None
    for key, value in (("input_tokens", incoming), ("output_tokens", outgoing),
                       ("cache_read_input_tokens", cached), ("cache_write_input_tokens", written),
                       ("reasoning_output_tokens", reasoning)):
        if value is not None:
            result[key] = value
    if incoming is not None and outgoing is not None:
        result["total_tokens"] = incoming + outgoing
    elif _count(raw.get("total_tokens")) is not None:
        result["total_tokens"] = raw["total_tokens"]
    return result


class AttemptUsage:
    """Small independent usage tap; it works with Langfuse and HTTP retention off."""

    def __init__(self, store, record, protocol):
        self.store, self.record, self.protocol = store, record, protocol
        self.raw = {}
        self.attempt = 0
        self.finished = True

    def start_attempt(self, _body, _headers):
        self.raw = {}
        self.attempt = self.record.report.upstream_attempts
        self.finished = False

    def response(self, payload, _stream):
        if hasattr(payload, "model_dump"):
            payload = payload.model_dump(exclude_unset=True)
        if not isinstance(payload, dict):
            return
        for container in (payload, payload.get("message"), payload.get("response")):
            if isinstance(container, dict) and isinstance(container.get("usage"), dict):
                _merge(self.raw, container["usage"])

    def finish_attempt(self, error=None):
        if self.finished:
            return
        self.finished = True
        try:
            counts = normalize_usage(self.raw, self.protocol)
        except (AttributeError, TypeError, ValueError) as exc:
            # A malformed usage object is still an actual, unaccounted attempt.
            # Count it as incomplete instead of silently reducing the denominator.
            self.store.fail(exc)
            counts = {}
        complete = (self.record.report.upstream_complete
                    and all(key in counts for key in ("input_tokens", "output_tokens")))
        self.store.attempt_finished(self.record, self.attempt, counts, self.raw, complete, error)

    def finish(self):
        report = self.record.report
        self.finish_attempt(report.errors[0] if report.errors and not report.upstream_complete else None)


def rollout_usage(summary):
    """Return final dataset usage only when all actual attempts reported base usage."""
    attempts = summary.get("attempts", 0)
    if not attempts or summary.get("complete_attempts") != attempts:
        return None
    coverage = summary.get("reported_attempts", {})
    result = {key: summary[key] for key in TOKEN_FIELDS
              if key in summary and coverage.get(key) == attempts}
    if not all(key in result for key in ("input_tokens", "output_tokens", "total_tokens")):
        return None
    if "cache_read_input_tokens" in result and result["input_tokens"] > 0:
        result["cache_hit_rate"] = result["cache_read_input_tokens"] / result["input_tokens"]
    return result


def langfuse_usage(counts):
    """Langfuse sums details: supply disjoint cache/reasoning buckets."""
    result = {key: counts[key] for key in ("input_tokens", "output_tokens", "total_tokens") if key in counts}
    for source, target, base in (("cache_read_input_tokens", "input_cached_tokens", "input_tokens"),
                                 ("cache_write_input_tokens", "input_cache_write_tokens", "input_tokens"),
                                 ("reasoning_output_tokens", "output_reasoning_tokens", "output_tokens")):
        if source in counts and base in result and counts[source] <= result[base]:
            result[target] = counts[source]
            result[base] -= counts[source]
    return {{"input_tokens": "input", "output_tokens": "output", "total_tokens": "total"}.get(key, key): value
            for key, value in result.items()}
