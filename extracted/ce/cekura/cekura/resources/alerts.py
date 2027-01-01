"""Alerts resource — configure and review observability alerts."""

from __future__ import annotations

from typing import Any, Dict, List

from cekura.resources._base import SyncResource, make_async


class Alerts(SyncResource):
    def list(self, **params: Any) -> List[Dict[str, Any]]:
        return self._http.request("GET", "/observability/v1/alerts/", params=params)

    def get(self, id: int) -> Dict[str, Any]:
        return self._http.request("GET", "/observability/v1/alerts/{id}/", params={"id": id})

    def create(self, **data: Any) -> Dict[str, Any]:
        return self._http.request("POST", "/observability/v1/alerts/", json_body=data)

    def update(self, id: int, **data: Any) -> Dict[str, Any]:
        return self._http.request(
            "PATCH", "/observability/v1/alerts/{id}/", params={"id": id}, json_body=data
        )

    def delete(self, id: int) -> Dict[str, Any]:
        return self._http.request("DELETE", "/observability/v1/alerts/{id}/", params={"id": id})

    def review(self, **params: Any) -> Dict[str, Any]:
        """Retrieve the alert review summary for a project."""
        return self._http.request("GET", "/observability/v1/alerts/review/", params=params)


AsyncAlerts = make_async(Alerts)
