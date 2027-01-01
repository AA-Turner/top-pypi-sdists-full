"""Results resource — view and manage evaluation run results."""

from __future__ import annotations

import time
from typing import Any, Dict, List

from cekura.resources._base import SyncResource, make_async

POLL_INTERVAL = 5
POLL_TIMEOUT = 3600

# Result statuses that end polling (the backend's terminal set).
TERMINAL_STATUSES = ("COMPLETED", "FAILED", "TIMEOUT", "CANCELLED")


class Results(SyncResource):
    def list(self, **params: Any) -> List[Dict[str, Any]]:
        return self._http.request("GET", "/test_framework/v1/results", params=params)

    def get(self, id: int) -> Dict[str, Any]:
        return self._http.request("GET", "/test_framework/v1/results/{id}", params={"id": id})

    def evaluate_metrics(self, id: int, **data: Any) -> Dict[str, Any]:
        """Re-evaluate metrics on a result."""
        return self._http.request(
            "POST", "/test_framework/v1/results/{id}/evaluate_metrics",
            params={"id": id}, json_body=data,
        )

    def rerun(self, id: int, **data: Any) -> Dict[str, Any]:
        """Rerun failed/specific runs in a result."""
        return self._http.request(
            "POST", "/test_framework/v1/results/{id}/rerun",
            params={"id": id}, json_body=data,
        )

    def delete_runs(self, id: int, **data: Any) -> Dict[str, Any]:
        return self._http.request(
            "POST", "/test_framework/v1/results/{id}/delete_runs",
            params={"id": id}, json_body=data,
        )

    def end_calls(self, id: int, **data: Any) -> Dict[str, Any]:
        return self._http.request(
            "POST", "/test_framework/v1/results/{id}/end_calls",
            params={"id": id}, json_body=data,
        )

    def ask_about_failures(self, id: int, **data: Any) -> Dict[str, Any]:
        """Ask an AI question about why runs in this result failed."""
        return self._http.request(
            "POST", "/test_framework/v1/results-external/{id}/ask_about_failures",
            params={"id": id}, json_body=data,
        )

    def create_shareable_link_token(self, id: int, **data: Any) -> Dict[str, Any]:
        """Generate a shareable link token for this result."""
        return self._http.request(
            "POST", "/test_framework/v1/results-external/{id}/create_shareable_link_token",
            params={"id": id}, json_body=data,
        )

    def export_runs(self, **params: Any) -> Dict[str, Any]:
        """Export result runs as a downloadable file."""
        return self._http.request(
            "GET", "/test_framework/v1/results-external/export_result_runs", params=params
        )

    def bulk_export_runs(self, **params: Any) -> Dict[str, Any]:
        """Export runs from multiple results in bulk."""
        return self._http.request(
            "GET", "/test_framework/v1/results-external/bulk_export_result_runs", params=params
        )

    def get_reports(self, **params: Any) -> Dict[str, Any]:
        """Retrieve summary reports for results."""
        return self._http.request(
            "GET", "/test_framework/v1/results-external/reports", params=params
        )

    def get_runs(self, run_ids: List[int]) -> Dict[str, Any]:
        """Get multiple runs by their IDs."""
        return self._http.request(
            "GET", "/test_framework/v1/runs/bulk",
            params={"ids": ",".join(str(i) for i in run_ids)},
        )

    def wait(
        self,
        id: int,
        poll_interval: int = POLL_INTERVAL,
        timeout: int = POLL_TIMEOUT,
    ) -> Dict[str, Any]:
        """Poll a result until it reaches a terminal state. Returns the final result."""
        elapsed = 0
        while elapsed < timeout:
            result = self.get(id)
            status = result.get("status", "").upper()
            if status in TERMINAL_STATUSES:
                return result
            time.sleep(poll_interval)
            elapsed += poll_interval
        raise TimeoutError(f"Result {id} did not complete within {timeout}s")


async def _async_wait(
    self, id: int, poll_interval: int = POLL_INTERVAL, timeout: int = POLL_TIMEOUT
) -> Dict[str, Any]:
    """Poll a result until it reaches a terminal state. Returns the final result."""
    import asyncio

    elapsed = 0
    while elapsed < timeout:
        result = await self.get(id)
        status = result.get("status", "").upper()
        if status in TERMINAL_STATUSES:
            return result
        await asyncio.sleep(poll_interval)
        elapsed += poll_interval
    raise TimeoutError(f"Result {id} did not complete within {timeout}s")


async def _async_get_runs(self, run_ids: List[int]) -> Dict[str, Any]:
    """Get multiple runs by their IDs."""
    return await self._http.request(
        "GET", "/test_framework/v1/runs/bulk",
        params={"ids": ",".join(str(i) for i in run_ids)},
    )


AsyncResults = make_async(Results, overrides={
    "wait": _async_wait,
    "get_runs": _async_get_runs,
})
