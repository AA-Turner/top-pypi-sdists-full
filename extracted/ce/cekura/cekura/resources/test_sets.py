"""Test sets resource — bundles of metrics for evaluation."""

from __future__ import annotations

from typing import Any, Dict

from cekura.resources._base import SyncResource, make_async


class TestSets(SyncResource):
    def create_from_run(self, **data: Any) -> Dict[str, Any]:
        """Create a test set from an existing scenario run."""
        return self._http.request(
            "POST", "/test_framework/test-sets/create_from_run", json_body=data
        )

    def create_from_call_log(self, **data: Any) -> Dict[str, Any]:
        """Create a test set from a production call log."""
        return self._http.request(
            "POST", "/test_framework/test-sets/create_from_call_log", json_body=data
        )


AsyncTestSets = make_async(TestSets)
