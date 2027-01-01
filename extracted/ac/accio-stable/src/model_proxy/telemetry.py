"""Shared observation dispatch and OTLP acknowledgement helpers."""

import json
import logging
import time

from model_proxy.types.telemetry import ExportState

logger = logging.getLogger(__name__)


def _attribute(key, value):
    if isinstance(value, list):
        encoded = {"arrayValue": {"values": [{"stringValue": item} for item in value]}}
    else:
        encoded = {"stringValue": value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)}
    return {"key": key, "value": encoded}


def observe(record, method, *args):
    """Telemetry must never become a protocol error, trigger retries or suppress cancellation."""
    if record.captures.usage is not None:
        try:
            getattr(record.captures.usage, method)(*args)
        except Exception:
            logger.exception("Usage capture failed: request_id=%s", record.report.request_id)
    if record.captures.telemetry is not None:
        try:
            getattr(record.captures.telemetry, method)(*args)
        except Exception:
            logger.warning("Langfuse capture failed: request_id=%s phase=%s", record.report.request_id, method)


def _acknowledgement(response):
    state, facts = ExportState.UNKNOWN, {'http_status': response.status_code}
    if response.is_success:
        partial = response.json().get('partialSuccess', {}) if response.content else {}
        state = ExportState.REJECTED if int(partial.get('rejectedSpans', 0)) else ExportState.ACKNOWLEDGED
        if partial:
            facts['partial_success'] = partial
    elif response.status_code == 429:
        state, facts['retry_at'] = ExportState.RETRY_WAIT, time.time() + 5
    elif 400 <= response.status_code < 500:
        state = ExportState.REJECTED
    if not response.is_success:
        facts['response_preview'] = response.text[:2048]
    return state, facts
