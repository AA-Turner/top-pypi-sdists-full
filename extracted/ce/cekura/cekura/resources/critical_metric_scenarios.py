"""Critical metric scenarios resource — read + update on triaged failure scenarios."""

from __future__ import annotations

from typing import Any, Dict, List

from cekura.resources._base import SyncResource, make_async


class CriticalMetricScenarios(SyncResource):
    def list(self, **params: Any) -> List[Dict[str, Any]]:
        return self._http.request(
            "GET", "/test_framework/v1/critical-metric-scenarios", params=params
        )

    def update(self, id: int, **data: Any) -> Dict[str, Any]:
        return self._http.request(
            "PATCH", "/test_framework/v1/critical-metric-scenarios/{id}",
            params={"id": id}, json_body=data,
        )


AsyncCriticalMetricScenarios = make_async(CriticalMetricScenarios)
