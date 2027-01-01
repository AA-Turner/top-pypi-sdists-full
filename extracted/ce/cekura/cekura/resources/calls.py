"""Calls resource — observability for production calls."""

from __future__ import annotations

from typing import Any, Dict, List

from cekura.resources._base import SyncResource, make_async


class Calls(SyncResource):
    def list(self, **params: Any) -> List[Dict[str, Any]]:
        return self._http.request("GET", "/observability/v1/call-logs", params=params)

    def get(self, id: int) -> Dict[str, Any]:
        return self._http.request("GET", "/observability/v1/call-logs/{id}", params={"id": id})

    def send(self, **data: Any) -> Dict[str, Any]:
        """Ingest a production call for evaluation (generic webhook)."""
        return self._http.request("POST", "/observability/v1/observe", json_body=data)

    def delete(self, id: int) -> Dict[str, Any]:
        return self._http.request(
            "DELETE", "/observability/v1/call-logs/{id}", params={"id": id}
        )

    def get_trace(self, id: int) -> Dict[str, Any]:
        """Retrieve the raw OpenTelemetry trace for a call log.

        Returns ``{'trace_id': ..., 'spans': ...}``. Raises ``NotFoundError``
        when the call log has no ``trace_id`` or the trace has expired from the
        trace backend.
        """
        # Routed by an explicit path(), not the router — the trailing slash is
        # required here (APPEND_SLASH is off on the backend).
        return self._http.request(
            "GET", "/observability/v1/call-logs/{id}/trace/", params={"id": id}
        )

    # --- Provider-specific observe endpoints ---

    def observe_retell(self, **data: Any) -> Dict[str, Any]:
        """Ingest a call from a Retell agent."""
        return self._http.request("POST", "/observability/v1/retell/observe", json_body=data)

    def observe_vapi(self, **data: Any) -> Dict[str, Any]:
        """Ingest a call from a VAPI agent."""
        return self._http.request("POST", "/observability/v1/vapi/observe", json_body=data)

    def observe_livekit(self, **data: Any) -> Dict[str, Any]:
        """Ingest a call from a LiveKit agent."""
        return self._http.request("POST", "/observability/v1/livekit/observe", json_body=data)

    def observe_pipecat(self, **data: Any) -> Dict[str, Any]:
        """Ingest a call from a Pipecat agent."""
        return self._http.request("POST", "/observability/v1/pipecat/observe", json_body=data)

    # --- Evaluation ---

    def evaluate_metrics(self, **data: Any) -> Dict[str, Any]:
        """Run metrics on calls."""
        return self._http.request(
            "POST", "/observability/v1/call-logs/evaluate_metrics", json_body=data
        )

    def rerun_evaluation(self, **data: Any) -> Dict[str, Any]:
        """Re-evaluate calls with current metric versions."""
        return self._http.request(
            "POST", "/observability/v1/call-logs/rerun_evaluation", json_body=data
        )

    # --- Scenario generation from calls ---

    def create_scenarios(self, **data: Any) -> Dict[str, Any]:
        """Generate test scenarios from call transcripts."""
        return self._http.request(
            "POST", "/observability/v1/call-logs/create_scenarios", json_body=data
        )

    def create_scenarios_progress(self, **params: Any) -> Dict[str, Any]:
        """Check progress of background scenario generation from calls."""
        return self._http.request(
            "GET", "/observability/v1/call-logs/create_scenarios_progress", params=params
        )

    # --- Export ---

    def export(self, **params: Any) -> Dict[str, Any]:
        """Export call logs as a downloadable file."""
        return self._http.request(
            "GET", "/observability/v1/call-logs/export_call_logs", params=params
        )

    def export_progress(self, **params: Any) -> Dict[str, Any]:
        """Check progress of a background call log export."""
        return self._http.request(
            "GET", "/observability/v1/call-logs/export_call_logs_progress", params=params
        )

    def analyze(self, **params: Any) -> Dict[str, Any]:
        """Analyze call logs with aggregated statistics."""
        return self._http.request(
            "GET", "/observability/v1/call-logs/analyze_call_logs", params=params
        )

    # --- File upload (audio / transcript) ---

    def get_upload_url(self, **data: Any) -> Dict[str, Any]:
        """Get a pre-signed S3 URL for uploading a call recording."""
        return self._http.request(
            "POST", "/observability/v1/call-logs/get-upload-url", json_body=data
        )

    def complete_upload(self, **data: Any) -> Dict[str, Any]:
        """Signal that a file upload to S3 is complete."""
        return self._http.request(
            "POST", "/observability/v1/call-logs/complete-upload", json_body=data
        )

    # --- Bulk operations ---

    def delete_bulk(self, **data: Any) -> Dict[str, Any]:
        """Delete multiple call logs at once."""
        return self._http.request(
            "POST", "/observability/v1/call-logs/delete_call_logs", json_body=data
        )

    # --- Filters ---

    def get_filters(self, **params: Any) -> Dict[str, Any]:
        """Get available filter values for call log queries."""
        return self._http.request(
            "GET", "/observability/v1/call-logs/filters", params=params
        )

    # --- Voting / feedback ---

    def mark_metric_vote(self, id: int, **data: Any) -> Dict[str, Any]:
        """Vote on a metric result for a call (thumbs up/down)."""
        return self._http.request(
            "POST", "/observability/v1/call-logs/{id}/mark_metric_vote",
            params={"id": id}, json_body=data,
        )

    def mark_critical_scenario_wrong(self, id: int, **data: Any) -> Dict[str, Any]:
        """Flag a call's critical scenario result as incorrect."""
        return self._http.request(
            "POST", "/observability/v1/call-logs/{id}/mark_critical_scenario_wrong",
            params={"id": id}, json_body=data,
        )

    def unmark_critical_scenario_wrong(self, id: int, **data: Any) -> Dict[str, Any]:
        """Remove the incorrect flag from a call's critical scenario result."""
        return self._http.request(
            "POST", "/observability/v1/call-logs/{id}/unmark_critical_scenario_wrong",
            params={"id": id}, json_body=data,
        )


AsyncCalls = make_async(Calls)
