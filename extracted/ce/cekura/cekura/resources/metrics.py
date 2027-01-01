"""Metrics resource — manage evaluation metrics."""

from __future__ import annotations

from typing import Any, Dict, List

from cekura.resources._base import SyncResource, make_async


class Metrics(SyncResource):
    def list(self, **params: Any) -> List[Dict[str, Any]]:
        return self._http.request("GET", "/test_framework/v1/metrics", params=params)

    def get(self, id: int) -> Dict[str, Any]:
        return self._http.request("GET", "/test_framework/v1/metrics/{id}", params={"id": id})

    def create(self, **data: Any) -> Dict[str, Any]:
        return self._http.request("POST", "/test_framework/v1/metrics", json_body=data)

    def update(self, id: int, **data: Any) -> Dict[str, Any]:
        return self._http.request(
            "PATCH", "/test_framework/v1/metrics/{id}", params={"id": id}, json_body=data
        )

    def delete(self, id: int) -> Dict[str, Any]:
        return self._http.request("DELETE", "/test_framework/v1/metrics/{id}", params={"id": id})

    # --- Generation ---

    def generate(self, **data: Any) -> Dict[str, Any]:
        """AI-generate metrics from agent description."""
        return self._http.request(
            "POST", "/test_framework/v1/metrics/generate_metrics", json_body=data
        )

    def generate_progress(self, **params: Any) -> Dict[str, Any]:
        """Check progress of background metric generation."""
        return self._http.request(
            "GET", "/test_framework/v1/metrics-external/generate_metrics_progress", params=params
        )

    def generate_clean_description(self, **data: Any) -> Dict[str, Any]:
        """AI-generate a cleaned description for a metric."""
        return self._http.request(
            "POST", "/test_framework/v1/metrics-external/generate_clean_description",
            json_body=data,
        )

    def generate_clean_description_bg(self, **data: Any) -> Dict[str, Any]:
        """AI-generate a cleaned metric description in the background."""
        return self._http.request(
            "POST", "/test_framework/v1/metrics/generate_clean_description_bg",
            json_body=data,
        )

    def generate_clean_description_progress(self, **params: Any) -> Dict[str, Any]:
        """Check progress of a background clean-description job."""
        return self._http.request(
            "GET", "/test_framework/v1/metrics/generate_clean_description_progress",
            params=params,
        )

    def generate_evaluation_trigger(self, **data: Any) -> Dict[str, Any]:
        """AI-generate an evaluation trigger condition for a metric."""
        return self._http.request(
            "POST", "/test_framework/v1/metrics-external/generate_evaluation_trigger",
            json_body=data,
        )

    def simplify_prompt(self, **data: Any) -> Dict[str, Any]:
        """Simplify a metric's LLM judge prompt."""
        return self._http.request(
            "POST", "/test_framework/v1/metrics-external/simplify_prompt", json_body=data
        )

    def simplify_prompt_progress(self, **params: Any) -> Dict[str, Any]:
        """Check progress of a background prompt simplification job."""
        return self._http.request(
            "GET", "/test_framework/v1/metrics-external/simplify_prompt_progress", params=params
        )

    # --- Bulk operations ---

    def bulk_create(self, metrics: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Create multiple metrics at once. Pass a list of metric dicts."""
        return self._http.request(
            "POST", "/test_framework/v1/metrics-external/bulk_create", json_body=metrics
        )

    def bulk_manage_agents(self, **data: Any) -> Dict[str, Any]:
        """Attach or detach metrics from multiple agents in bulk."""
        return self._http.request(
            "POST", "/test_framework/v1/metrics-external/bulk_manage_agents", json_body=data
        )

    def bulk_toggle_settings(self, **data: Any) -> Dict[str, Any]:
        """Toggle enabled/disabled settings for multiple metrics."""
        return self._http.request(
            "POST", "/test_framework/v1/metrics-external/bulk-toggle-settings", json_body=data
        )

    def delete_bulk(self, **data: Any) -> Dict[str, Any]:
        """Delete multiple metrics at once."""
        return self._http.request(
            "POST", "/test_framework/v1/metrics-external/delete_metrics", json_body=data
        )

    # --- Preview / Labs ---

    def preview(self, metric_data: Dict[str, Any], **params: Any) -> Dict[str, Any]:
        """Preview a metric evaluation on sample data.

        Args:
            metric_data: dict with metric definition (name, prompt, type, eval_type, etc.)
            **params: additional params like agent_id, project_id, call_log_ids, run_ids
        """
        return self._http.request(
            "POST", "/test_framework/v1/metrics-external/preview",
            json_body={"metric_data": metric_data, **params},
        )

    def preview_progress(self, **params: Any) -> Dict[str, Any]:
        """Check progress of a background preview job."""
        return self._http.request(
            "GET", "/test_framework/v1/metrics/preview-progress", params=params
        )

    def run_reviews(self, id: int, **data: Any) -> Dict[str, Any]:
        """Run the labs metric improvement pipeline."""
        return self._http.request(
            "POST", "/test_framework/v1/metrics/{id}/run_reviews",
            params={"id": id}, json_body=data,
        )

    def run_reviews_progress(self, **params: Any) -> Dict[str, Any]:
        """Check progress of a labs improvement job."""
        return self._http.request(
            "GET", "/test_framework/v1/metrics/run_reviews_progress", params=params
        )

    # --- Per-metric evaluation helpers ---

    def evaluate_advance_metric(self, id: int, **data: Any) -> Dict[str, Any]:
        """Run an advanced evaluation for a single metric."""
        return self._http.request(
            "POST", "/test_framework/v1/metrics-external/{id}/evaluate_advance_metric",
            params={"id": id}, json_body=data,
        )

    def evaluate_basic_metric(self, id: int, **data: Any) -> Dict[str, Any]:
        """Run a basic evaluation for a single metric."""
        return self._http.request(
            "POST", "/test_framework/v1/metrics-external/{id}/evaluate_basic_metric",
            params={"id": id}, json_body=data,
        )

    def evaluate_llm_judge_metric(self, id: int, **data: Any) -> Dict[str, Any]:
        """Run an LLM judge evaluation for a single metric."""
        return self._http.request(
            "POST", "/test_framework/v1/metrics-external/{id}/evaluate_llm_judge_metric",
            params={"id": id}, json_body=data,
        )

    def add_to_predefined_metrics(self, id: int, **data: Any) -> Dict[str, Any]:
        """Promote a custom metric to the predefined metrics library."""
        return self._http.request(
            "POST", "/test_framework/v1/metrics-external/{id}/add_to_predefined_metrics",
            params={"id": id}, json_body=data,
        )

    def variables(self, id: int, **data: Any) -> Dict[str, Any]:
        """Update template variables for a metric."""
        return self._http.request(
            "POST", "/test_framework/v1/metrics-external/{id}/variables",
            params={"id": id}, json_body=data,
        )


AsyncMetrics = make_async(Metrics)
