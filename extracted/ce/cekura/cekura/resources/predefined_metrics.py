"""Predefined metrics resource — read-only catalog of platform metric templates."""

from __future__ import annotations

from typing import Any, Dict, List

from cekura.resources._base import SyncResource, make_async


class PredefinedMetrics(SyncResource):
    def list(self, **params: Any) -> List[Dict[str, Any]]:
        return self._http.request(
            "GET", "/test_framework/v1/predefined-metrics", params=params
        )

    def copy(self, **data: Any) -> Dict[str, Any]:
        """Copy one or more predefined metrics into a project/agent."""
        return self._http.request(
            "POST", "/test_framework/v1/predefined-metrics/copy/", json_body=data
        )


AsyncPredefinedMetrics = make_async(PredefinedMetrics)
