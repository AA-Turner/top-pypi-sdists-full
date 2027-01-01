"""Projects resource — organize agents, evaluators, and metrics."""

from __future__ import annotations

from typing import Any, Dict, List

from cekura.resources._base import SyncResource, make_async


class Projects(SyncResource):
    def list(self, **params: Any) -> List[Dict[str, Any]]:
        return self._http.request("GET", "/user/v1/projects", params=params)

    def get(self, id: int) -> Dict[str, Any]:
        return self._http.request("GET", "/user/v1/projects/{id}", params={"id": id})

    def create(self, **data: Any) -> Dict[str, Any]:
        return self._http.request("POST", "/user/v1/projects", json_body=data)

    def update(self, id: int, **data: Any) -> Dict[str, Any]:
        return self._http.request(
            "PATCH", "/user/v1/projects/{id}", params={"id": id}, json_body=data
        )

    def delete(self, id: int) -> Dict[str, Any]:
        return self._http.request("DELETE", "/user/v1/projects/{id}", params={"id": id})


AsyncProjects = make_async(Projects)
