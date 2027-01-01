"""Scenario improvement sessions resource."""

from __future__ import annotations

from typing import Any, Dict, List

from cekura.resources._base import SyncResource, make_async


class ScenarioImprovementSessions(SyncResource):
    def list(self, **params: Any) -> List[Dict[str, Any]]:
        return self._http.request(
            "GET", "/test_framework/v1/scenario-improvement-sessions", params=params
        )

    def get(self, id: int) -> Dict[str, Any]:
        return self._http.request(
            "GET", "/test_framework/v1/scenario-improvement-sessions/{id}",
            params={"id": id},
        )

    def create(self, **data: Any) -> Dict[str, Any]:
        return self._http.request(
            "POST", "/test_framework/v1/scenario-improvement-sessions", json_body=data
        )

    def update(self, id: int, **data: Any) -> Dict[str, Any]:
        return self._http.request(
            "PATCH", "/test_framework/v1/scenario-improvement-sessions/{id}",
            params={"id": id}, json_body=data,
        )


AsyncScenarioImprovementSessions = make_async(ScenarioImprovementSessions)
