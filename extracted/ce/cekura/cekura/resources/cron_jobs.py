"""CronJobs resource — schedule recurring evaluation runs."""

from __future__ import annotations

from typing import Any, Dict, List

from cekura.resources._base import SyncResource, make_async


class CronJobs(SyncResource):
    def list(self, **params: Any) -> List[Dict[str, Any]]:
        return self._http.request("GET", "/schedules/v1/cron-jobs-external", params=params)

    def get(self, id: int) -> Dict[str, Any]:
        return self._http.request(
            "GET", "/schedules/v1/cron-jobs-external/{id}", params={"id": id}
        )

    def create(self, **data: Any) -> Dict[str, Any]:
        """Schedule a recurring evaluator run (cron expression)."""
        return self._http.request(
            "POST", "/schedules/v1/cron-jobs-external", json_body=data
        )

    def update(self, id: int, **data: Any) -> Dict[str, Any]:
        return self._http.request(
            "PATCH", "/schedules/v1/cron-jobs-external/{id}", params={"id": id}, json_body=data
        )

    def delete(self, id: int) -> Dict[str, Any]:
        return self._http.request(
            "DELETE", "/schedules/v1/cron-jobs-external/{id}", params={"id": id}
        )


AsyncCronJobs = make_async(CronJobs)
