"""OTLP-JSON output for ``build_traces``."""

import copy
from typing import Any, Dict, Iterable, List, Mapping, Optional

from pycarlo.features.agent_adaptor import rules
from pycarlo.features.agent_adaptor._span import Trace
from pycarlo.features.agent_adaptor.encoding import encode_attributes
from pycarlo.features.agent_adaptor.errors import TraceOutputError


def to_resource_spans(
    traces: Iterable[Trace], resource_attributes: Optional[Mapping[str, Any]] = None
) -> List[Dict[str, Any]]:
    """OTLP-JSON ``ResourceSpans``, one per trace, in the order given.

    One element per trace keeps each trace whole when the runtime batches or splits a
    request. The instrumentation scope is left for the runtime to set, and resource
    attributes must not include ``mcd.*``, ``montecarlo.agent_name`` or
    ``montecarlo.agent_mcon``. Serialize with ``canonical_json`` for byte-identical output.

    The MC runtime must stamp ``montecarlo.agent_name`` on spans, or ``service.name`` must be
    in the resource attributes, or AO drops feedback rows. The instrumentation scope alone
    is not enough.
    """
    resource = {"attributes": encode_attributes(rules.resource_attributes(resource_attributes))}
    result = []
    seen = set()
    for trace in traces:
        if not isinstance(trace, Trace):
            raise TraceOutputError("to_resource_spans takes Trace objects")
        if trace.trace_id in seen:
            raise TraceOutputError(f"Trace {trace.trace_id} appears more than once")
        seen.add(trace.trace_id)
        result.append(
            {
                "resource": copy.deepcopy(resource),
                "scopeSpans": [{"spans": copy.deepcopy(list(trace.spans))}],
            }
        )
    return result
