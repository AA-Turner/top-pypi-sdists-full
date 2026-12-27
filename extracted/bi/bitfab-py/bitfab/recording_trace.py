from __future__ import annotations

from typing import Any

import requests

from bitfab.http import retry_transient_failures
from bitfab.replay import _recorded_span
from bitfab.sandbox import RecordedSpan


class RecordingTraceError(LookupError):
    pass


def linked_recorded_spans(
    client: Any, trace_id: str, prefix: str
) -> list[RecordedSpan]:
    try:
        listed = retry_transient_failures(
            lambda: client.spans.list_all(trace_id),
            f"listing the spans of trace {trace_id}",
        )
        found = [
            _recorded_span(client, {"spanId": span["id"], "spanName": span["name"]})
            for span in listed
            if (span["name"] or "").startswith(prefix)
        ]
    except requests.HTTPError as error:
        if error.response is not None and error.response.status_code == 404:
            raise RecordingTraceError(
                f"trace {trace_id} was not found in this organization"
            ) from error
        raise RecordingTraceError(
            f"trace {trace_id} could not be read ({error})"
        ) from error
    except Exception as error:
        raise RecordingTraceError(
            f"trace {trace_id} could not be read ({type(error).__name__}: {error})"
        ) from error
    return [span for span in found if span is not None]
