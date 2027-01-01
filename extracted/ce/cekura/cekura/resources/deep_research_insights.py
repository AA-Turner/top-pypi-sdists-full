"""Deep Research insights resource.

Project-wide audits that read a window of recent call logs and cluster what
went wrong into failure modes. Distinct from ``metric_failure_mode_insights``,
which audits one metric's failing calls at a time.
"""

from __future__ import annotations

from typing import Any, Dict, List

from cekura.resources._base import SyncResource, make_async, omit_none

_BASE = "/observability/v1/deep-research-insights"


class DeepResearchInsights(SyncResource):
    def list(self, **params: Any) -> List[Dict[str, Any]]:
        return self._http.request("GET", _BASE + "/", params=params)

    def get(self, id: int) -> Dict[str, Any]:
        return self._http.request("GET", _BASE + "/{id}/", params={"id": id})

    def delete(self, id: int) -> Dict[str, Any]:
        return self._http.request("DELETE", _BASE + "/{id}/", params={"id": id})

    def pricing(self, project: int, **params: Any) -> Dict[str, Any]:
        """Credit cost of running a Deep Research audit for the project."""
        return self._http.request(
            "GET", _BASE + "/pricing/", params={"project": project, **params}
        )

    def generate(
        self,
        project: int,
        window_days: int = None,
        max_calls: int = None,
        focus: str = None,
        **data: Any,
    ) -> Dict[str, Any]:
        """Kick off a Deep Research audit for a project.

        Args:
            project: project ID (required).
            window_days: days of call history to audit, 1-30. Backend default
                is 7 when omitted.
            max_calls: cap on calls read, 10-1000. Backend default is 500.
            focus: free-text research focus, passed to the audit verbatim. An
                unusable focus falls back to a full audit.
        """
        return self._http.request(
            "POST",
            _BASE + "/generate/",
            json_body=omit_none(
                project=project,
                window_days=window_days,
                max_calls=max_calls,
                focus=focus,
                **data,
            ),
        )

    def dismiss_mode(
        self,
        project: int,
        mode_title: str,
        insight: int = None,
        mode_details: str = None,
        mode_severity: str = None,
        note: str = None,
        **data: Any,
    ) -> Dict[str, Any]:
        """Suppress a Deep Research failure mode project-wide.

        Args:
            project: project ID (required).
            mode_title: exact title of the failure mode to suppress.
            insight: the Deep Research insight the mode was seen on.
            mode_details / mode_severity: stored alongside the dismissal.
            note: optional reason. A bare dismissal is fine.
        """
        return self._http.request(
            "POST",
            _BASE + "/dismiss_mode/",
            json_body=omit_none(
                project=project,
                mode_title=mode_title,
                insight=insight,
                mode_details=mode_details,
                mode_severity=mode_severity,
                note=note,
                **data,
            ),
        )


AsyncDeepResearchInsights = make_async(DeepResearchInsights)
