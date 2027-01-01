"""OTLP/JSON encoding of a single span.

The OTLP/JSON encoding is the protobuf JSON mapping of the OTLP messages with
the deviations the OTLP specification defines: trace and span ids are
lowercase hex strings instead of base64, and enum values are integers. Keys
stay lowerCamelCase; 64-bit integers (timestamps, int attribute values) are
decimal strings, as in the protobuf JSON mapping.
"""

from __future__ import annotations

import base64
from typing import Any, Dict, List

from google.protobuf.json_format import MessageToDict
from opentelemetry.exporter.otlp.proto.common.trace_encoder import encode_spans
from opentelemetry.sdk.trace import ReadableSpan

# Id fields of ``Span`` and ``Span.Link`` that OTLP/JSON writes as hex.
ID_FIELDS = ("traceId", "spanId", "parentSpanId")


def span_to_otlp_json(span: ReadableSpan) -> Dict[str, Any]:
    """Encode *span* as an OTLP/JSON ``ExportTraceServiceRequest``.

    The request holds one resource span with one scope span with the single
    span, so each message is self-contained: it carries the span's resource
    (``service.name``, ``deployment.environment.name``) and instrumentation
    scope.

    Args:
        span: An ended span.

    Returns:
        The request as a JSON-serialisable dict.
    """
    request = MessageToDict(encode_spans([span]), use_integers_for_enums=True)
    for encoded_span in otlp_json_spans(request):
        _hex_ids(encoded_span)
        for link in encoded_span.get("links", []):
            _hex_ids(link)
    return request


def _hex_ids(encoded: Dict[str, Any]) -> None:
    """Replace the base64 ids protobuf JSON emits with OTLP/JSON hex ids."""
    for field in ID_FIELDS:
        value = encoded.get(field)
        if isinstance(value, str):
            encoded[field] = base64.b64decode(value).hex()


def otlp_json_spans(request: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Return the spans of an OTLP/JSON trace request, across resources and scopes.

    Args:
        request: An OTLP/JSON ``ExportTraceServiceRequest``.

    Returns:
        The encoded spans in request order.
    """
    return [
        encoded_span
        for resource_span in request.get("resourceSpans", [])
        for scope_span in resource_span.get("scopeSpans", [])
        for encoded_span in scope_span.get("spans", [])
    ]
