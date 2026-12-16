"""Trace helpers for Monte Carlo agent adaptors.

An adaptor reads an agent platform's trace data and turns it into OTLP-JSON for Monte Carlo
Agent Observability (AO). These helpers enforce Monte Carlo's Agent Trace Output Rules, version
``OUTPUT_RULES_VERSION``. Pure Python: no network, no clock, no randomness.
"""

from pycarlo.features.agent_adaptor.constants import (
    INSTRUMENTATION_SCOPE_NAME,
    OUTPUT_RULES_VERSION,
    SEMCONV_VERSION,
)
from pycarlo.features.agent_adaptor.encoding import (
    canonical_json,
    format_timestamp,
    parse_timestamp,
    to_unix_nanos,
)
from pycarlo.features.agent_adaptor.errors import TraceOutputError
from pycarlo.features.agent_adaptor.feedback import user_feedback
from pycarlo.features.agent_adaptor.ids import scoped_id, span_id, trace_id
from pycarlo.features.agent_adaptor.otlp import to_resource_spans
from pycarlo.features.agent_adaptor.trace_builder import (
    CostInputs,
    SpanError,
    Trace,
    TraceBuilder,
    text_message,
)

__all__ = [
    "CostInputs",
    "INSTRUMENTATION_SCOPE_NAME",
    "OUTPUT_RULES_VERSION",
    "SEMCONV_VERSION",
    "SpanError",
    "Trace",
    "TraceBuilder",
    "TraceOutputError",
    "canonical_json",
    "format_timestamp",
    "parse_timestamp",
    "scoped_id",
    "span_id",
    "text_message",
    "to_resource_spans",
    "to_unix_nanos",
    "trace_id",
    "user_feedback",
]
