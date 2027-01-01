"""RunViewsMixin, Client's methods: expression views and timeline_events over a run's series (twin:
app/runs/metrics/expressions)."""

from __future__ import annotations
from dataclasses import dataclass
from typing import Any

from probe.generated.api_paths import (
    RUN_TIMELINE_EVENTS,
    RUN_VIEWS,
    RUN_VIEWS_PREVIEW,
    RUN_VIEW_DATA,
    TIMELINE_EVENT,
    VIEW,
)
from .....models import (
    MetricViewCreate,
    MetricViewPatch,
    MetricViewPreviewRequest)


#: On every timeline answer, whose body is a bare list: "true" when that part of it is cut, else "false".
_EVENTS_CUT_HEADER = "X-Timeline-Events-Truncated"
_BUILT_EVENTS_CUT_HEADER = "X-Timeline-Built-Events-Truncated"
#: The route's own `limit` when none is asked for.
_DEFAULT_TIMELINE_LIMIT = 1000


@dataclass(frozen=True)
class RunTimeline:
    """A run's timeline as one read answers it: what the run sent, then what the server adds (`is_built`)."""

    events: list[dict]
    #: Sent events that matched are left out: read on with a larger `limit`, or a step range.
    is_cut: bool
    #: Older events the server adds are left out: a checkpoint is found by its step range.
    is_built_cut: bool


def _view_spec(spec: Any) -> dict:
    """Normalize an expression-view spec through ``probe.expr``.

    An ``Expr``, a bare node dict, and a full ``{"expression": ...}`` mapping are
    all accepted and all validated. Imported lazily: ``expr`` pulls the generated
    models, and a client that never touches views should not pay for them.
    """
    from ....reads import expr as expr_module

    return expr_module.spec(spec)


class RunViewsMixin:
    """Part of Client: its methods run with `self` the Client; compose() folds them into Client."""

    # -- expression views (read-time computed panels, research-os 0088) ------
    def create_view(self, run_id: str, name: str, spec: Any, *, can_queue: bool = False) -> dict | None:
        """Save an expression view on a run — a formula over series the run has
        already logged, evaluated at READ time (no points are stored).

        ``spec`` is a :class:`probe.expr.Expr`, a node dict, or a full
        ``{"expression": ...}`` mapping; all three normalize through
        :func:`probe.expr.spec`, which validates before anything reaches the
        wire. Names are unique per run among live views.

        Works on a COMPLETED run: a view reads the catalog, it does not append to
        the run's history. Nothing about finishing a run closes this door.

        ``can_queue``: as `update_run`'s (outbox T9.12)."""
        body = MetricViewCreate(name=name, spec=_view_spec(spec)).model_dump(mode="json", exclude_none=True)
        if can_queue:
            return self.write("POST", RUN_VIEWS.format(run_ref=run_id), body)
        return self.transport.post(RUN_VIEWS.format(run_ref=run_id), body)

    def list_views(self, run_id: str) -> list[dict]:
        """Every live view on a run, with its spec and provenance."""
        return self.transport.get(RUN_VIEWS.format(run_ref=run_id))

    def update_view(
        self,
        view_id: str,
        *,
        name: str | None = None,
        spec: Any = None,
        expected_updated_at: str | None = None,
        can_queue: bool = False,
    ) -> dict | None:
        """Rename a view and/or replace its expression. Omitted fields are left
        alone — this is a PATCH, not a whole-row write.

        ``spec`` REPLACES the stored expression whole. ``expected_updated_at``
        is the view's ``updated_at`` as you read it: the server then refuses
        (409, carrying the current name, spec and ``updated_at``) instead of
        overwriting an edit made since. Omitted, the write is unconditional. ``can_queue``: as `update_run`'s."""
        body: dict = {}
        if name is not None:
            body["name"] = name
        if spec is not None:
            body["spec"] = _view_spec(spec)
        if not body:
            raise ValueError("update_view needs a name or a spec to change")
        # AFTER the emptiness check: a precondition alone changes nothing.
        if expected_updated_at is not None:
            body["expected_updated_at"] = expected_updated_at
        patch = MetricViewPatch(**body).model_dump(mode="json", exclude_none=True)
        if can_queue:
            return self.write("PATCH", VIEW.format(view_id=view_id), patch)
        return self.transport.patch(VIEW.format(view_id=view_id), patch)

    def delete_view(self, view_id: str) -> None:
        """Soft-delete a view. The series it read are untouched."""
        self.transport.delete(VIEW.format(view_id=view_id))

    def view_data(
        self,
        run_id: str,
        view_id: str,
        *,
        step_from: int | None = None,
        step_to: int | None = None,
        max_points: int | None = None,
    ) -> dict:
        """Evaluate a saved view and return its curve.

        Read the envelope, not just ``points``: ``missing_inputs`` names series
        the expression referenced that the run has none of, ``dropped_nonfinite``
        counts steps whose result was NaN/inf (a divide-by-zero), and
        ``truncated`` says the input scan hit its bound before the range ended.
        An empty ``points`` with a populated ``missing_inputs`` is a typo in the
        spec, not a run with no data."""
        params = {
            param: value
            for param, value in {
                "step_from": step_from,
                "step_to": step_to,
                "max_points": max_points,
            }.items()
            if value is not None
        }
        return self.transport.get(RUN_VIEW_DATA.format(run_ref=run_id, view_id=view_id), params=params or None)

    def preview_view(
        self,
        run_id: str,
        spec: Any,
        *,
        step_from: int | None = None,
        step_to: int | None = None,
        max_points: int | None = None,
    ) -> dict:
        """Evaluate a spec WITHOUT saving it — same envelope as :meth:`view_data`.

        The check to run before :meth:`create_view`: a spec that names a series
        the run never logged comes back with ``missing_inputs`` here, instead of
        being saved as a panel that renders empty for everyone."""
        body = MetricViewPreviewRequest(
            spec=_view_spec(spec),
            step_from=step_from,
            step_to=step_to,
            **({"max_points": max_points} if max_points is not None else {}),
        )
        return self.transport.post(
            RUN_VIEWS_PREVIEW.format(run_ref=run_id),
            body.model_dump(mode="json", exclude_none=True),
        )

    def read_run_timeline(self, run_id: str, **filters: Any) -> RunTimeline:
        """A run's timeline events (the write path is ``Run.timeline_event``) and whether any are left out, by
        `run_timeline_events`'s filters."""
        params = {name: value for name, value in filters.items() if value is not None}
        page = self.transport.get_page(RUN_TIMELINE_EVENTS.format(run_ref=run_id), params=params or None)
        said = page.headers.get(_EVENTS_CUT_HEADER)
        # A server from before the header: a full answer may be cut.
        is_cut = len(page.items) >= params.get("limit", _DEFAULT_TIMELINE_LIMIT) if said is None else said == "true"
        return RunTimeline(page.items, is_cut=is_cut, is_built_cut=page.headers.get(_BUILT_EVENTS_CUT_HEADER) == "true")

    def run_timeline_events(
        self,
        run_id: str,
        *,
        event_type: str | None = None,
        parent_event_id: str | None = None,
        step_from: int | None = None,
        step_to: int | None = None,
        rollout: str | None = None,
        limit: int | None = None,
    ) -> list[dict]:
        """`read_run_timeline`'s events alone. `rollout` (a rollout event id) answers that rollout's whole tree and takes
        no other filter."""
        return self.read_run_timeline(
            run_id, event_type=event_type, parent_event_id=parent_event_id, step_from=step_from, step_to=step_to,
            rollout=rollout, limit=limit,
        ).events

    def get_timeline_event(self, event_id: str) -> dict:
        return self.transport.get(TIMELINE_EVENT.format(event_id=event_id))
