"""Personalities resource — caller personalities for test scenarios."""

from __future__ import annotations

from typing import Any, Dict, List

from cekura.resources._base import SyncResource, make_async


class Personalities(SyncResource):
    def list(self, **params: Any) -> List[Dict[str, Any]]:
        return self._http.request("GET", "/test_framework/v1/personalities", params=params)

    def get(self, id: int) -> Dict[str, Any]:
        return self._http.request("GET", "/test_framework/v1/personalities/{id}", params={"id": id})

    def create(self, **data: Any) -> Dict[str, Any]:
        """Create a new caller personality."""
        return self._http.request(
            "POST", "/test_framework/v1/personalities", json_body=data
        )

    # --- Project-scoped enable/disable ---

    def enable_for_project(self, project_id: int, **data: Any) -> Dict[str, Any]:
        """Enable one or more personalities for an entire project."""
        return self._http.request(
            "POST", "/user/v1/projects/{id}/enable_personalities",
            params={"id": project_id}, json_body=data,
        )

    def disable_for_project(self, project_id: int, **data: Any) -> Dict[str, Any]:
        """Disable one or more personalities for an entire project."""
        return self._http.request(
            "POST", "/user/v1/projects/{id}/disable_personalities",
            params={"id": project_id}, json_body=data,
        )


AsyncPersonalities = make_async(Personalities)
