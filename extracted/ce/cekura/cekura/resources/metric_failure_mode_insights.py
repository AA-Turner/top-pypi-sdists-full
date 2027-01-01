"""Metric failure-mode insights resource.

Deep-research audit rows that cluster a metric's failing calls into failure
modes, and turn a failure mode into a reproducible test scenario.
"""

from __future__ import annotations

from typing import Any, Dict, List

from cekura.resources._base import UNSET, SyncResource, body, make_async

_BASE = "/observability/v1/metric-failure-mode-insights"


class MetricFailureModeInsights(SyncResource):
    def list(self, **params: Any) -> List[Dict[str, Any]]:
        return self._http.request("GET", _BASE + "/", params=params)

    def get(self, id: int) -> Dict[str, Any]:
        return self._http.request("GET", _BASE + "/{id}/", params={"id": id})

    def delete(self, id: int) -> Dict[str, Any]:
        return self._http.request("DELETE", _BASE + "/{id}/", params={"id": id})

    def generate(self, **data: Any) -> Dict[str, Any]:
        """Trigger an insight audit for a single metric."""
        return self._http.request("POST", _BASE + "/generate/", json_body=data)

    def bulk_generate(self, **data: Any) -> Dict[str, Any]:
        """Trigger insight audits for every eligible metric in the project."""
        return self._http.request("POST", _BASE + "/bulk_generate/", json_body=data)

    def available_dates(self, **params: Any) -> Dict[str, Any]:
        """List calendar dates that have a generated insight for the project."""
        return self._http.request("GET", _BASE + "/available_dates/", params=params)

    def pricing(self, **params: Any) -> Dict[str, Any]:
        """Retrieve pricing for generating insights."""
        return self._http.request("GET", _BASE + "/pricing/", params=params)

    def failure_rates(self, project: int, **params: Any) -> Dict[str, Any]:
        """Failure rates per metric over the project's insight history."""
        return self._http.request(
            "GET", _BASE + "/failure-rates/", params={"project": project, **params}
        )

    # --- Accumulating failure categories ---

    def categories(self, project: int, **params: Any) -> Dict[str, Any]:
        """List accumulating failure categories for a project's metrics.

        Args:
            project: project ID (required).
            metric_name: optional, narrow to one metric's accumulator.
        """
        return self._http.request(
            "GET", _BASE + "/categories/", params={"project": project, **params}
        )

    def category_calls(
        self, category_slug: str, project: int, metric_id: int, **params: Any
    ) -> Dict[str, Any]:
        """List the example calls collected under one accumulating category.

        Args:
            category_slug: the category's slug.
            project: project ID (required).
            metric_id: metric whose accumulator holds the category (required).
            date_from / date_to: optional ISO date bounds.
        """
        return self._http.request(
            "GET",
            _BASE + "/categories/{category_slug}/calls/",
            params={
                "category_slug": category_slug,
                "project": project,
                "metric_id": metric_id,
                **params,
            },
        )

    def category_delete(
        self, category_slug: str, project: int, metric_id: int
    ) -> Dict[str, Any]:
        """Delete an accumulating failure category."""
        return self._http.request(
            "DELETE",
            _BASE + "/categories/{category_slug}/delete/",
            params={
                "category_slug": category_slug,
                "project": project,
                "metric_id": metric_id,
            },
        )

    def category_fix_metric(
        self,
        category_slug: str,
        project: int,
        failure_mode_index: int,
        feedback: str,
        expected_value: Any = UNSET,
        metric_id: int = None,
        **data: Any,
    ) -> Dict[str, Any]:
        """Add an accumulating category's example calls to Labs.

        Sibling of :meth:`fix_metric` keyed on a category slug instead of an
        (insight, failure-mode) pair.

        Args:
            category_slug: the category's slug.
            project: project ID (required).
            failure_mode_index: zero-based index of the failure mode.
            feedback: the human note recorded on each Labs review.
            expected_value: label to pin as the expected result — ``True``/
                ``False`` for binary metrics, 0-5 for ratings, a number for
                numeric metrics, or ``None`` for N/A. Omit to record a pass.
            metric_id: target one metric's accumulator. When omitted the slug
                must be unique across the project's accumulators.
        """
        return self._http.request(
            "POST",
            _BASE + "/categories/{category_slug}/fix-metric/",
            params={
                "category_slug": category_slug,
                "project": project,
                "metric_id": metric_id,
            },
            json_body=body(
                failure_mode_index=failure_mode_index,
                feedback=feedback,
                expected_value=expected_value,
                **data,
            ),
        )

    # --- Acting on a failure mode ---

    def fix_metric(
        self,
        id: int,
        failure_mode_index: int,
        feedback: str,
        expected_value: Any = UNSET,
        **data: Any,
    ) -> Dict[str, Any]:
        """Add one failure mode's example calls to Labs for metric improvement.

        Args:
            id: metric failure-mode insight ID.
            failure_mode_index: zero-based index of the failure mode within the
                insight's ``failure_modes`` list.
            feedback: the human note recorded on each Labs review.
            expected_value: label to pin as the expected result — ``True``/
                ``False`` for binary metrics, 0-5 for ratings, a number for
                numeric metrics, or ``None`` for N/A. Omit to record a pass.
        """
        return self._http.request(
            "POST",
            _BASE + "/{id}/fix-metric/",
            params={"id": id},
            json_body=body(
                failure_mode_index=failure_mode_index,
                feedback=feedback,
                expected_value=expected_value,
                **data,
            ),
        )

    def reproduce(
        self,
        id: int,
        failure_mode_index: int,
        agent: int,
        max_attempts: int = UNSET,
        redact_transcripts: bool = False,
        **data: Any,
    ) -> Dict[str, Any]:
        """Reproduce a failure mode by running a drafted scenario against an agent.

        Drafts a scenario from the failure mode, then runs it until a run fails
        the insight's metric (``reproduced``) or the attempt budget is spent
        (``exhausted``). Poll the returned session via
        ``insight_reproduction_sessions.get``.

        Args:
            id: metric failure-mode insight ID.
            failure_mode_index: zero-based index of the failure mode.
            agent: ID of the agent to reproduce against.
            max_attempts: cap on run attempts. Backend default when omitted.
            redact_transcripts: strip personal identifiers from example call
                transcripts before drafting the scenario (default False).
        """
        return self._http.request(
            "POST",
            _BASE + "/{id}/reproduce/",
            params={"id": id},
            json_body=body(
                failure_mode_index=failure_mode_index,
                agent=agent,
                max_attempts=max_attempts,
                redact_transcripts=redact_transcripts,
                **data,
            ),
        )

    def failure_mode_agents(self, id: int, **params: Any) -> Dict[str, Any]:
        """Resolve which agents a failure mode's example calls belong to."""
        return self._http.request(
            "GET", _BASE + "/{id}/failure-mode-agents/", params={"id": id, **params}
        )

    def generate_scenario(
        self,
        id: int,
        failure_mode_index: int,
        agent: int,
        redact_transcripts: bool = False,
        **data: Any,
    ) -> Dict[str, Any]:
        """Turn one failure mode of an insight into a test scenario for an agent.

        Args:
            id: metric failure-mode insight ID.
            failure_mode_index: zero-based index of the failure mode within the
                insight's ``failure_modes`` list.
            agent: ID of the agent the generated scenario should target.
            redact_transcripts: strip personal identifiers from example call
                transcripts before drafting the scenario (default False).

        Returns a ``progress_id`` to poll via ``scenarios.generate_progress``.
        """
        return self._http.request(
            "POST",
            _BASE + "/{id}/generate-scenario/",
            params={"id": id},
            json_body={
                "failure_mode_index": failure_mode_index,
                "agent": agent,
                "redact_transcripts": redact_transcripts,
                **data,
            },
        )


AsyncMetricFailureModeInsights = make_async(MetricFailureModeInsights)
