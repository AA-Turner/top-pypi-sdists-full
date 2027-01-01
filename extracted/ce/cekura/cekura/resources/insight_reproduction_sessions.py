"""Insight reproduction sessions resource (read-only).

A session is created by ``metric_failure_mode_insights.reproduce()``. It drafts
a scenario from a failure mode and runs it against the agent until a run fails
the insight's metric (``status='reproduced'``, with ``reproducing_result`` set)
or the attempt budget is spent (``status='exhausted'``). Poll ``get()`` for
progress.
"""

from __future__ import annotations

from typing import Any, Dict, List

from cekura.resources._base import SyncResource, make_async

_BASE = "/observability/v1/insight-reproduction-sessions"


class InsightReproductionSessions(SyncResource):
    def list(self, project: int, **params: Any) -> List[Dict[str, Any]]:
        """List reproduction sessions for a project.

        Args:
            project: project ID. Required — the collection is tenant-scoped by
                this filter and returns nothing without it.
            insight: optional, narrow to one insight's sessions.
        """
        return self._http.request(
            "GET", _BASE + "/", params={"project": project, **params}
        )

    def get(self, id: int, **params: Any) -> Dict[str, Any]:
        return self._http.request("GET", _BASE + "/{id}/", params={"id": id, **params})


AsyncInsightReproductionSessions = make_async(InsightReproductionSessions)
