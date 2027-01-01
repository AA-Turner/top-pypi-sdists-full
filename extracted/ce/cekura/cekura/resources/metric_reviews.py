"""Metric reviews resource — labs feedback workflow for metric improvement."""

from __future__ import annotations

from typing import Any, Dict

from cekura.resources._base import SyncResource, make_async


class MetricReviews(SyncResource):
    def process_feedbacks(self, **data: Any) -> Dict[str, Any]:
        """Kick off processing of accumulated metric feedbacks (labs pipeline)."""
        return self._http.request(
            "POST", "/test_framework/metric-reviews/process_feedbacks", json_body=data
        )

    def process_feedbacks_progress(self, **params: Any) -> Dict[str, Any]:
        """Poll progress of a running process_feedbacks job."""
        return self._http.request(
            "GET", "/test_framework/metric-reviews/process_feedbacks_progress", params=params
        )

    def update(self, id: int, **data: Any) -> Dict[str, Any]:
        """Partial-update a single metric review entry."""
        return self._http.request(
            "PATCH", "/test_framework/metric-reviews/{id}", params={"id": id}, json_body=data
        )


AsyncMetricReviews = make_async(MetricReviews)
