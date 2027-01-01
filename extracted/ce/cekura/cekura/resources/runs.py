"""Runs resource — manage individual evaluation run records."""

from __future__ import annotations

from typing import Any, Dict, List

from cekura.resources._base import SyncResource, make_async


class Runs(SyncResource):
    def list(self, **params: Any) -> List[Dict[str, Any]]:
        return self._http.request("GET", "/test_framework/v1/runs-external", params=params)

    def get(self, id: int) -> Dict[str, Any]:
        return self._http.request("GET", "/test_framework/v1/runs-external/{id}", params={"id": id})

    def update(self, id: int, **data: Any) -> Dict[str, Any]:
        return self._http.request(
            "PATCH", "/test_framework/v1/runs-external/{id}", params={"id": id}, json_body=data
        )

    def delete(self, id: int) -> Dict[str, Any]:
        return self._http.request(
            "DELETE", "/test_framework/v1/runs-external/{id}", params={"id": id}
        )

    def get_trace(self, id: int) -> Dict[str, Any]:
        """Retrieve the raw OpenTelemetry trace for a simulation run.

        Returns ``{'trace_id': ..., 'spans': ...}``. Check the run's
        ``trace_id`` first — an empty one means no trace was recorded and this
        raises ``NotFoundError``. Pass the run's integer id, not its provider
        call id or its ``trace_id``.
        """
        # Routed by an explicit path() under `runs/`, not the router — no
        # `runs-external` alias exists and the trailing slash is required.
        return self._http.request(
            "GET", "/test_framework/v1/runs/{id}/trace/", params={"id": id}
        )

    def end_call(self, id: int) -> Dict[str, Any]:
        """End an in-progress call for this run."""
        return self._http.request(
            "POST", "/test_framework/v1/runs-external/{id}/end_call", params={"id": id}
        )

    def get_listen_url(self, id: int) -> Dict[str, Any]:
        """Get a live listen URL for an in-progress run."""
        return self._http.request(
            "GET", "/test_framework/v1/runs-external/{id}/get_listen_url", params={"id": id}
        )

    def mark_metric_vote(self, id: int, **data: Any) -> Dict[str, Any]:
        """Vote on a metric result for this run (thumbs up/down)."""
        return self._http.request(
            "POST", "/test_framework/v1/runs-external/{id}/mark_metric_vote",
            params={"id": id}, json_body=data,
        )

    def mark_expected_outcome_vote(self, id: int, **data: Any) -> Dict[str, Any]:
        """Vote on whether the expected outcome was met."""
        return self._http.request(
            "POST", "/test_framework/v1/runs-external/{id}/mark_expected_outcome_vote",
            params={"id": id}, json_body=data,
        )

    def mark_critical_scenario_wrong(self, id: int, **data: Any) -> Dict[str, Any]:
        """Flag this run's critical scenario result as incorrect."""
        return self._http.request(
            "POST", "/test_framework/v1/runs-external/{id}/mark_critical_scenario_wrong",
            params={"id": id}, json_body=data,
        )

    def unmark_critical_scenario_wrong(self, id: int, **data: Any) -> Dict[str, Any]:
        """Remove the incorrect flag from this run's critical scenario result."""
        return self._http.request(
            "POST", "/test_framework/v1/runs-external/{id}/unmark_critical_scenario_wrong",
            params={"id": id}, json_body=data,
        )

    def run_expected_outcome_bg(self, id: int, **data: Any) -> Dict[str, Any]:
        """Queue an expected-outcome evaluation for a run.

        Returns a ``progress_id`` to poll via
        :meth:`run_expected_outcome_progress`. The synchronous endpoint this
        replaces was removed from the backend.
        """
        return self._http.request(
            "POST", "/test_framework/v1/runs-external/{id}/run_expected_outcome_bg",
            params={"id": id}, json_body=data,
        )

    def run_expected_outcome_progress(self, **params: Any) -> Dict[str, Any]:
        """Check progress of a background expected-outcome evaluation."""
        return self._http.request(
            "GET", "/test_framework/v1/runs-external/run_expected_outcome_progress",
            params=params,
        )

    def bulk(self, **params: Any) -> Dict[str, Any]:
        """Fetch multiple runs by their IDs."""
        return self._http.request(
            "GET", "/test_framework/v1/runs-external/bulk", params=params
        )


AsyncRuns = make_async(Runs)
