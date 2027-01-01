"""TestProfiles resource — manage reusable test configuration profiles."""

from __future__ import annotations

from typing import Any, Dict, List

from cekura.resources._base import SyncResource, make_async


class TestProfiles(SyncResource):
    def list(self, **params: Any) -> List[Dict[str, Any]]:
        return self._http.request("GET", "/test_framework/v1/test-profiles-external", params=params)

    def get(self, id: int) -> Dict[str, Any]:
        return self._http.request(
            "GET", "/test_framework/v1/test-profiles-external/{id}", params={"id": id}
        )

    def create(self, **data: Any) -> Dict[str, Any]:
        return self._http.request(
            "POST", "/test_framework/v1/test-profiles-external", json_body=data
        )

    def update(self, id: int, **data: Any) -> Dict[str, Any]:
        return self._http.request(
            "PATCH", "/test_framework/v1/test-profiles-external/{id}",
            params={"id": id}, json_body=data,
        )

    def delete(self, id: int) -> Dict[str, Any]:
        return self._http.request(
            "DELETE", "/test_framework/v1/test-profiles-external/{id}", params={"id": id}
        )


AsyncTestProfiles = make_async(TestProfiles)
