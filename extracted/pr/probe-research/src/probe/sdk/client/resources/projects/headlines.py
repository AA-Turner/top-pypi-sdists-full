"""HeadlinesMixin, Client's methods: headline metric and best-run picks for a project, experiment
or workspace (twins: app/projects, app/projects/workspaces)."""

from __future__ import annotations
from typing import Any
from urllib.parse import quote

from probe.generated.api_paths import (
    PROJECT_BEST,
    PROJECT_EXPERIMENT_METRIC,
    PROJECT_METRIC,
    WORKSPACE_BEST,
)


class HeadlinesMixin:
    """Part of Client: its methods run with `self` the Client; compose() folds them into Client."""

    # -- the declared headline metric and the best pick ------------------------
    #
    # Declarations with a history of who said so, never computed. Who wrote one
    # comes from the credential: every token -- this client's included -- is an
    # AGENT, a dashboard login a PERSON. An agent over a person's metric is 409
    # `METRIC_IS_A_PERSONS`, over a person's current pick 409 `PICK_IS_A_PERSONS`
    # (`ConflictError.detail` names who picked what and when). There is no
    # override: the person changes theirs from the dashboard.

    def get_project_metric(self, project_id: str) -> dict:
        """The headline metric a project resolves to (its own, else the nearest
        ancestor's): ``{anchor, metric | null, cleared_here}``."""
        return self.transport.get(PROJECT_METRIC.format(project_ref=project_id))

    def set_project_metric(
        self, project_id: str, key: str, *, goal: str, reduce: str | None = None, can_queue: bool = False
    ) -> dict | None:
        """Declare the metric that ranks a project's work: ``key`` as runs log it
        (``test/acc``), ``goal`` ``max`` or ``min`` (never inferred), ``reduce``
        ``final`` (the server's default: a run's final value) or ``best`` (its
        series' extreme along ``goal``). Its experiments inherit
        it. ``project_id`` is the project's uuid (writes take uuids). ``can_queue``: a send Probe did not answer
        is queued (`Client.write`) and None returned (outbox T9.13)."""
        body: dict[str, Any] = {"key": key, "goal": goal}
        if reduce is not None:
            body["reduce"] = reduce
        if can_queue:
            return self.write("PUT", PROJECT_METRIC.format(project_ref=project_id), body)
        return self.transport.put(PROJECT_METRIC.format(project_ref=project_id), body)

    def clear_project_metric(self, project_id: str, *, can_queue: bool = False) -> dict | None:
        """Clear a project's own metric, so it inherits its parent's again (``can_queue`` as above)."""
        if can_queue:
            return self.write("DELETE", PROJECT_METRIC.format(project_ref=project_id), None)
        return self.transport.delete(PROJECT_METRIC.format(project_ref=project_id))

    def get_experiment_metric(self, experiment_id: str, *, project_id: str | None = None) -> dict:
        """The headline metric an experiment resolves to: its own override, else
        its project's, else the nearest ancestor's."""
        return self._on_experiment(
            lambda p, e: self.transport.get(PROJECT_EXPERIMENT_METRIC.format(project_ref=p, experiment_ref=e)),
            experiment_id,
            project_id,
        )

    def set_experiment_metric(
        self,
        experiment_id: str,
        key: str,
        *,
        goal: str,
        reduce: str | None = None,
        project_id: str | None = None,
        can_queue: bool = False,
    ) -> dict | None:
        """Override one experiment's headline metric (the arguments of
        :meth:`set_project_metric`)."""
        body: dict[str, Any] = {"key": key, "goal": goal}
        if reduce is not None:
            body["reduce"] = reduce
        if can_queue:
            return self._on_experiment(
                lambda p, e: self.write("PUT", PROJECT_EXPERIMENT_METRIC.format(project_ref=p, experiment_ref=e), body),
                experiment_id, project_id, can_queue=True)
        return self._on_experiment(
            lambda p, e: self.transport.put(PROJECT_EXPERIMENT_METRIC.format(project_ref=p, experiment_ref=e), body),
            experiment_id,
            project_id,
        )

    def clear_experiment_metric(
        self, experiment_id: str, *, project_id: str | None = None, can_queue: bool = False
    ) -> dict | None:
        """Clear an experiment's override, so it inherits its project's again (``can_queue`` as above)."""
        if can_queue:
            return self._on_experiment(
                lambda p, e: self.write("DELETE", PROJECT_EXPERIMENT_METRIC.format(project_ref=p, experiment_ref=e), None),
                experiment_id, project_id, can_queue=True)
        return self._on_experiment(
            lambda p, e: self.transport.delete(PROJECT_EXPERIMENT_METRIC.format(project_ref=p, experiment_ref=e)),
            experiment_id,
            project_id,
        )

    def get_project_best(self, project_id: str, *, history: int | None = None) -> dict:
        """A project's current best pick and its events, newest first:
        ``{scope, pick | null, history}`` (``history`` events read, at most 50)."""
        params = {"history": history} if history is not None else None
        return self.transport.get(PROJECT_BEST.format(project_ref=project_id), params=params)

    def pick_project_best(
        self, project_id: str, experiment_id: str, *, reason: str | None = None, can_queue: bool = False
    ) -> dict | None:
        """Pick an experiment of the project's tree as its best. ``reason`` (one
        or two sentences) is required from an agent, so from every token. Both
        ids are uuids. ``can_queue``: a send Probe did not answer is queued (`Client.write`) and None
        returned (outbox T9.13)."""
        body: dict[str, Any] = {"experiment_id": str(experiment_id)}
        if reason is not None:
            body["reason"] = reason
        if can_queue:
            return self.write("POST", PROJECT_BEST.format(project_ref=project_id), body)
        return self.transport.post(PROJECT_BEST.format(project_ref=project_id), body)

    def clear_project_best(
        self, project_id: str, *, reason: str | None = None, can_queue: bool = False
    ) -> dict | None:
        """Clear a project's pick. History is never replayed: after a clear the
        project has no pick until the next one. ``can_queue`` as :meth:`pick_project_best`."""
        params = {"reason": reason} if reason else None
        if can_queue and reason:  # queued whole: the reason rides in the path's query, which no key covers
            return self.write("DELETE", f"/v1/projects/{project_id}/best?reason={quote(reason)}", None)
        if can_queue:
            return self.write("DELETE", PROJECT_BEST.format(project_ref=project_id), None)
        return self.transport.request(
            "DELETE", PROJECT_BEST.format(project_ref=project_id), params=params, idempotent=True
        ).json()

    def get_workspace_best(self, workspace_id: str, *, history: int | None = None) -> dict:
        """A workspace's current best pick and its events (as :meth:`get_project_best`)."""
        params = {"history": history} if history is not None else None
        return self.transport.get(WORKSPACE_BEST.format(workspace_id=workspace_id), params=params)

    def pick_workspace_best(
        self, workspace_id: str, experiment_id: str, *, reason: str | None = None, can_queue: bool = False
    ) -> dict | None:
        """Pick an experiment of the workspace's projects as its best (the rules
        of :meth:`pick_project_best`, ``can_queue`` too)."""
        body: dict[str, Any] = {"experiment_id": str(experiment_id)}
        if reason is not None:
            body["reason"] = reason
        if can_queue:
            return self.write("POST", WORKSPACE_BEST.format(workspace_id=workspace_id), body)
        return self.transport.post(WORKSPACE_BEST.format(workspace_id=workspace_id), body)

    def clear_workspace_best(
        self, workspace_id: str, *, reason: str | None = None, can_queue: bool = False
    ) -> dict | None:
        """Clear a workspace's pick (``can_queue`` as :meth:`pick_project_best`)."""
        params = {"reason": reason} if reason else None
        if can_queue and reason:
            return self.write("DELETE", f"/v1/workspaces/{workspace_id}/best?reason={quote(reason)}", None)
        if can_queue:
            return self.write("DELETE", WORKSPACE_BEST.format(workspace_id=workspace_id), None)
        return self.transport.request(
            "DELETE", WORKSPACE_BEST.format(workspace_id=workspace_id), params=params, idempotent=True
        ).json()
