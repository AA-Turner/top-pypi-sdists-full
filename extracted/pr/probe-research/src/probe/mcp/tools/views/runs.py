"""run views: card, record, trajectory, metrics, events, saved views, sandbox diff, reproduce, handoff."""

from __future__ import annotations
from typing import Any
from ....generated.code_state import make_agent_record
from ....generated.metric_vocabulary import MetricKind, is_hardware_kind
from ....generated.trainer_metrics import find_matched_trainers, is_other_reward
from ....sdk import errors
from ....sdk.client import RunTimeline
from ....sdk.values.run_command_words import CommandListPart
from ....shared.reads.search_contract import (
    EntityType,
    MissingMarker)
from ....shared.reads.status_labels import add_event_labels, add_status_labels
from probe.mcp.tools.shaping.cards import _entity_projection, _record_field
from probe.mcp.tools.view import _Req, _ViewData
from probe.mcp.tools.views.files import _PAGE_FETCH

# `limit` ceilings from schema/openapi.json.
_EVENT_BACKEND_MAX = 10_000  # GET /v1/runs/{id}/timeline/events
#: `GET /v1/runs/{id}/commands` serves at most 500 a call (`after=` cursor, by seq); the view walks up to 2,000.
_COMMAND_ROUTE_PAGE = 500
_COMMAND_BACKEND_MAX = 2_000
_METRIC_BACKEND_MAX = 100_000  # GET /v1/runs/{id}/metrics
#: Catalog rows view `metrics` reads: the run bundle's bound (`BUNDLE_SERIES_LIMIT`), so a run past it reads as
#: "10,000 of N" here as on its page. The rest: `view_options.search`, or `metrics` mode=series by key.
_METRIC_CATALOG_PAGE = 10_000
#: A catalog read's answer for "this list is the provider's cut, not the run's whole catalog" (W&B).
_CATALOG_COVERAGE_HEADER = "X-Probe-Catalog-Coverage"

#: What a saved metric view row keeps. `run_id` goes: it is the run asked about.
_SAVED_VIEW_FIELDS = ("id", "name", "spec", "created_by", "created_at", "updated_at")

#: What an edit row keeps: what it did to which data, who and why, and whether it is undone. `run_id`
#: (the run asked about), `customer_id` and the apply job's `phase` go.
_EDIT_FIELDS = (
    "id", "seq", "op", "target", "args", "reason", "actor_kind", "actor", "state", "counts", "revert_of",
    "reverted_by", "config_before", "error", "created_at", "applied_at",
)  # fmt: skip

#: What a command row keeps: the ask, who made it, what happened and why. `run_id` (the run asked about) and the
#: claiming writer session go.
_COMMAND_FIELDS = (
    "id", "seq", "kind", "args", "state", "requested_by", "note", "reason", "result", "write_epoch", "created_at",
    "claimed_at", "ended_at",
)  # fmt: skip
#: What the commands view says about the run itself (`?with=writer`, first page only): the kinds it accepts now,
#: whether a writer is there to take one, and its last check-in. A server older than them leaves them out.
_COMMAND_WRITER_FIELDS = ("accepts", "writer", "writer_seen_at", "writer_role")

#: The bundle's metric part alone: `BundleInclude.METRICS` (app/runs/reads/run_bundle.py). Sessions, files and
#: event counts cost ~650 ms p50 the metrics view never reads; an older server ignores it.
_BUNDLE_METRICS = "metrics"


#: What an `is_other_reward` key is called, and all that is said: its writer is unknown (event anchors and trial
#: links come from any `run.log(timeline_event_id=...)`, not only Harbor).
_OTHER_REWARD_NOTE = "not this trainer's score"


def _keep_found_other_rewards(block: dict, found: list[dict]) -> dict:
    """`block` with only the `other_rewards` a search found: the score and its look-alikes stay whole, but a run's
    hundreds of per-task `.../reward` keys would cut a one-row search into pages (/review)."""
    found_keys = {str(row.get("key")).lower() for row in found}
    others = [row for row in block.get("other_rewards", []) if row["key"].lower() in found_keys]
    kept = {name: value for name, value in block.items() if name != "other_rewards"}
    return {**kept, "other_rewards": others} if others else kept


def _get_reward_curves(series: list[dict]) -> list[dict]:
    """Each matched trainer's reward curve and the look-alikes the run logged, with the list's title and doc,
    in the run's own key spelling and kind. Matched over every row but hardware (never a trainer's curve, whatever its key); bare `reward` is in no entry,
    so it (and any other `.../reward` key) is named under `other_rewards` (`is_other_reward`)."""
    recorded: dict[str, dict[str, str]] = {}
    for row in series:
        kind, key = str(row.get("kind")), str(row.get("key"))
        held = recorded.get(key.lower())
        # One row per key, as the page's resolver picks it: the first, unless a later one is the person's code.
        if not is_hardware_kind(kind) and (
            held is None or (kind == MetricKind.MODEL and held["kind"] != MetricKind.MODEL)
        ):
            recorded[key.lower()] = {"kind": kind, "key": key}
    blocks = []
    for trainer in find_matched_trainers(recorded):
        look_alikes = [
            {**recorded[item.key.lower()], "title": item.title, "doc": item.doc}
            for item in trainer.look_alikes
            if item.key.lower() in recorded
        ]
        score = recorded[trainer.score.key.lower()]
        block = {"trainer": trainer.name, **score, "title": trainer.score.title, "doc": trainer.score.doc,
                 "look_alikes": look_alikes}  # fmt: skip
        other_rewards = [
            {**row, "note": _OTHER_REWARD_NOTE} for row in recorded.values() if is_other_reward(trainer, row["key"])
        ]
        if other_rewards:
            block["other_rewards"] = other_rewards
        blocks.append(block)
    return blocks


def _group_keys_by_kind(series: list[dict]) -> dict[str, list[str]]:
    """Every metric key name once per kind, in catalog order; dimension variants share a name."""
    keys: dict[str, dict[str, None]] = {}
    for row in series:
        keys.setdefault(str(row.get("kind")), {})[str(row.get("key"))] = None
    return {kind: list(names) for kind, names in keys.items()}


class RunViewsMixin:
    """Part of ResearchReadService: its methods run with `self` the ResearchReadService; compose() folds them into ResearchReadService."""

    def _view_card(self, entity: dict, request: _Req) -> _ViewData:
        """The entity projection is assembled once, without extra source reads."""
        return _ViewData()

    def _view_record(self, entity: dict, request: _Req) -> _ViewData:
        """Explicit full-record/field access, paged at the common delivery boundary."""
        entity = make_agent_record(entity)
        if "field" not in request.filters:
            return _ViewData(payload={"record": entity})
        path, value = _record_field(entity, request.filters["field"])
        return _ViewData(payload={"record": value, "field": path})

    def _view_trajectory(self, entity: dict, request: _Req) -> _ViewData:
        """The events on the run timeline: what the run sent, then what the server adds (`is_built`: `event_type` `run`,
        `machine` and `checkpoint`). The run bundle carries event_type COUNTS, so before
        this an agent could see that 500 rollouts happened and not one of what they
        did — the sharpest gap for an RL-pitched product."""
        run_id = str(entity["id"])
        timeline: RunTimeline | None = None

        def fetch(limit: int) -> list[dict]:
            nonlocal timeline
            timeline = self.source.read_run_timeline(run_id, limit=limit, **request.filters)
            return timeline.events

        timeline_events, more, capped = self._bounded(fetch, request.offset, _EVENT_BACKEND_MAX)
        missing = []
        if capped and timeline.is_cut:
            missing.append(MissingMarker.EVENTS_BEYOND_BACKEND_LIMIT)
        if timeline.is_built_cut:
            missing.append(MissingMarker.BUILT_EVENTS_BEYOND_SERVER_LIMIT)
        return _ViewData(
            payload={"filters": request.filters or None},
            rows=timeline_events,
            rows_key="timeline_events",
            missing=missing,
            more_beyond=more,
        )

    def _metric_points(self, run_id: str, *, limit: int, **filters: Any) -> list[dict]:
        """Raw points for a run, from wherever that run actually keeps them.

        A MIRRORED run (W&B live sync, say) stores a passport rather than a copy
        of its points, so the raw-row route refuses it with
        `unsupported_source_query` -- a raw row has nowhere to carry the
        provider's coverage receipt. That refusal names the door that does
        (`/v1/series/query`), so it is a ROUTING INSTRUCTION, not a failure to
        hand back to the agent: surfacing it is what made every mirrored run
        read as having no metrics at all."""
        try:
            return self.source.run_metrics(run_id, limit=limit, **filters)
        except errors.ValidationError as exc:
            detail = exc.detail if isinstance(exc.detail, dict) else {}
            if detail.get("code") != "unsupported_source_query":
                raise
        keys = [k for k in (filters.get("key"),) if k]
        body: dict[str, Any] = {"keys": keys} if keys else {}
        if filters.get("kind"):
            body["kind"] = filters["kind"]
        result = self.source.query_series([run_id], **body) or {}
        rows: list[dict] = []
        for series in result.get("series") or ():
            for point in series.get("points") or ():
                rows.append(
                    {
                        "run_id": series.get("run_id", run_id),
                        "kind": series.get("kind"),
                        "key": series.get("key"),
                        "dimensions": series.get("dimensions") or {},
                        "step_index": point.get("step_index"),
                        "wall_clock": point.get("wall_clock"),
                        "value": point.get("value"),
                    }
                )
                if len(rows) >= limit:
                    return rows
        return rows

    def _view_metrics(self, entity: dict, request: _Req) -> _ViewData:
        """Series summaries by default; `filters.key` drills through to the raw
        points. Progressive disclosure inside one view, rather than dumping every
        metric point a run ever logged."""
        run_id = str(entity["id"])
        if request.filters.get("key"):
            # `search` narrows the catalog only; the points route takes no such filter.
            point_filters = {name: value for name, value in request.filters.items() if name != "search"}
            points, more, capped = self._bounded(
                lambda limit: self._metric_points(run_id, limit=limit, **point_filters),
                request.offset,
                _METRIC_BACKEND_MAX,
            )
            return _ViewData(
                payload={"granularity": "points", "filters": request.filters},
                rows=points,
                rows_key="points",
                missing=[MissingMarker.METRIC_POINTS_BEYOND_BACKEND_LIMIT] if capped else [],
                more_beyond=more,
            )
        raw_search = request.filters.get("search")
        search = str(raw_search).strip() or None if raw_search is not None else None
        kind = request.filters.get("kind") or None
        payload: dict[str, Any] = {"granularity": "series_summary", "filters": request.filters or None}
        # A search's first page reads the bundle too, for the top cards and the reward block (3221a551-7: agents search
        # "reward", and a page without the block never said what the score measures).
        key_metrics, whole_catalog = (None, None) if request.offset else self._read_metric_bundle(run_id)
        if whole_catalog is not None and not search:
            # The bundle's rows are the whole catalog, in the order a later page's `/series` read gives them; `all_keys`
            # names every kind's keys, and `kind` narrows the summaries below.
            series, next_cursor, is_partial = whole_catalog, None, False
        else:
            # The server keeps one kind before it pages, so a kind's series are never crowded out by another's.
            page = self.source.run_series_page(run_id, limit=_METRIC_CATALOG_PAGE, search=search, kind=kind)
            series, next_cursor = page.items, page.next_cursor
            # One kind's page names one kind's keys, never every key the run logged.
            is_partial = page.headers.get(_CATALOG_COVERAGE_HEADER) == "partial" or kind is not None
        if not request.offset:
            # The fixed part, paid before any summary: a budget cut drops summaries, never a key name,
            # so an agent never reads a cut page as "not logged".
            payload["all_keys"] = _group_keys_by_kind(series)
            if (
                next_cursor
                or is_partial
                or any((row.get("read_provenance") or {}).get("coverage") == "partial" for row in series)
            ):
                # The first catalog page only, one kind's page, or a W&B catalog cut at its provider's series cap
                # (the header says so even when `search` leaves no row to carry the flag).
                payload["all_keys_partial"] = True
            if key_metrics is not None:
                payload["key_metrics"] = key_metrics  # [] = the page pins nothing
            # From the whole catalog, never a search's rows: those would drop a score's look-alikes.
            catalog = whole_catalog if whole_catalog is not None else (None if search else series)
            reward_curves = _get_reward_curves(catalog) if catalog is not None else None
            if reward_curves and search:
                reward_curves = [_keep_found_other_rewards(block, series) for block in reward_curves]
            if reward_curves:
                payload["reward_curves"] = reward_curves
        if kind:  # a server older than the `kind` filter ignores it
            series = [row for row in series if row.get("kind") == kind]
        missing = [MissingMarker.SERIES_BEYOND_CATALOG_PAGE] if next_cursor else []
        return _ViewData(payload=payload, rows=series, rows_key="series", missing=missing)

    def _read_metric_bundle(self, run_id: str) -> tuple[list[dict] | None, list[dict] | None]:
        """The run page's top cards and its catalog in one read: the bundle's metric part (the page's own resolver).
        The cards are None (absent = unknown, never `[]` = nothing pinned) on a failed read, a provider error or a
        server older than the field. The rows are None, so the view reads its `/series` page instead, on a failed
        read, a provider error, a catalog cut at the bundle's bound or more rows than one page: every page of the view
        reads the same rows."""
        try:
            bundle = self.source.bundle(run_id, include=_BUNDLE_METRICS)
        except errors.RosError:
            return None, None
        if bundle.get("source_error"):
            return None, None
        pinned = bundle.get("key_metrics")
        key_metrics = (
            [{"kind": row.get("kind"), "key": row.get("key")} for row in pinned if isinstance(row, dict)]
            if isinstance(pinned, list)
            else None
        )
        rows = list(bundle.get("series") or [])
        # The server's bound (BUNDLE_SERIES_LIMIT) and this view's page are both 10,000 today; never rely on it.
        is_whole = bundle.get("complete_catalog") is not False and len(rows) <= _METRIC_CATALOG_PAGE
        return key_metrics, rows if is_whole else None

    def _question_of(self, entity: dict, missing: list[str]) -> str | None:
        """A run's question lives on its experiment. Appends to `missing` rather
        than raising: a run whose experiment vanished is still worth reading, and
        the envelope is where that absence gets reported.

        A PROJECT-DIRECT run (experiment_id null WITH a project_id, the W&B
        shape) legitimately has no experiment — no question, and no missing
        marker either: nothing failed to load. The marker is reserved for a run
        that names an experiment this call could not read, and for old rows
        that carry neither id (pre-project_id backends)."""
        experiment_id = entity.get("experiment_id")
        if not experiment_id:
            if not entity.get("project_id"):
                missing.append(MissingMarker.EXPERIMENT)
            return None
        try:
            # The run row names the project it is filed under: one request.
            project_id = entity.get("project_id")
            return self.source.experiment(
                str(experiment_id), project_id=str(project_id) if project_id else None
            ).get("question")
        except errors.NotFoundError:
            missing.append(MissingMarker.EXPERIMENT)
            return None

    def _view_reproduce(self, entity: dict, request: _Req) -> _ViewData:
        """The server-assembled reproduction record (research-os /reproduce), not a
        client-side re-derivation. This used to hand back the same bundle as three
        other views, then assembled the manifest here; now the backend — the one
        place that reads execution record, launch, code snapshot, inputs, lockfiles,
        edges and event environments together — assembles it and this view delegates.

        Atomic: never truncated. A reproduction manifest with fields dropped to fit
        reproduces nothing, so overflow is REPORTED by ``get_entity``
        (``token_budget_exceeded``) instead of corrupting the answer.

        The envelope's ``missing`` carries the server's ``completeness.missing``
        verbatim — the reproduction-BLOCKING gaps (no execution record, no code
        snapshot, a launch slot that failed to capture) — so this view still reads
        ``partial`` when a run cannot be fully rebuilt. ``advisories`` stay in the
        payload's ``completeness`` block: they are judgment calls (no notes, no
        inputs decision) and legacy gaps (a pre-capture-core run has no launch
        context), never a degraded response."""
        record = add_status_labels(make_agent_record(self.source.reproduce(str(entity["id"]))))
        completeness = record.get("completeness") or {}
        return _ViewData(payload=record, missing=list(completeness.get("missing") or []))

    def _view_handoff(self, entity: dict, request: _Req) -> _ViewData:
        """What a new session needs to continue.

        This is the one view the run bundle was always right for — state, series,
        lineage, and event_type counts that say a trajectory EXISTS and is worth a
        view="trajectory" call. The bug was never the bundle; it was four views
        sharing it. Artifacts are the part that scales, so they are the rows."""
        bundle = self.source.bundle(str(entity["id"]))
        missing: list[str] = []
        question = self._question_of(entity, missing)
        artifacts = bundle.get("artifacts") or []
        total = bundle.get("artifact_total")
        # The bundle's artifact list is capped SERVER-side (200) while artifact_total
        # counts them all, and the route takes no offset — so a cursor here would
        # page an already-truncated list and hand back an empty page as if it were
        # the end. Say it plainly and name the uncapped door instead: on a 5000-
        # artifact run this view would otherwise emit 200 and report `complete`.
        if isinstance(total, int) and total > len(artifacts):
            missing.append(MissingMarker.ARTIFACTS_BEYOND_BUNDLE_LIMIT)
        # The bundle stops at 10,000 series (pins first); view="metrics" with `search` reaches the rest.
        catalog_cut = bundle.get("complete_catalog") is False
        if catalog_cut:
            missing.append(MissingMarker.SERIES_BEYOND_CATALOG_PAGE)
        return _ViewData(
            payload={
                "question": question,
                "run": _entity_projection(EntityType.RUN, bundle.get("run") or {}, card=True),
                "series": bundle.get("series"),
                **({"catalog_series_count": bundle.get("catalog_series_count")} if catalog_cut else {}),
                "event_types": bundle.get("event_types"),
                "artifact_total": total,
                "parent_run_id": bundle.get("parent_run_id"),
                "child_run_ids": bundle.get("child_run_ids"),
                # A source-backed run whose provider read failed comes back with
                # an EMPTY catalog and the reason here; without it `series: []`
                # reads as "this run logged no metrics".
                **(
                    {"source_error": bundle["source_error"]}
                    if bundle.get("source_error")
                    else {}
                ),
            },
            rows=artifacts,
            rows_key="artifacts",
            missing=missing,
        )

    def _view_events(self, entity: dict, request: _Req) -> _ViewData:
        return _ViewData(rows=add_event_labels(self.source.run_events(str(entity["id"])), entity), rows_key="events")

    def _view_run_views(self, entity: dict, request: _Req) -> _ViewData:
        """The metric views saved on this run, each with its expression `spec`.
        `updated_at` is kept: it is the precondition a view edit sends."""
        rows = [
            {key: row[key] for key in _SAVED_VIEW_FIELDS if row.get(key) is not None}
            for row in self.source.run_views(str(entity["id"]))
            if isinstance(row, dict)
        ]
        return _ViewData(rows=rows, rows_key="views")

    def _build_run_commands_view(self, entity: dict, request: _Req) -> _ViewData:
        """What was asked of the run while it ran, oldest first: a checkpoint, an LR change or a stop explains a turn
        in its curves; a refused or expired row says why nothing happened. The first page also says what the run
        accepts now and whether its writer is there (`_COMMAND_WRITER_FIELDS`)."""
        run_id = str(entity["id"])
        writer: dict[str, Any] | None = {} if request.offset == 0 else None
        rows, more, capped = self._bounded(
            lambda limit: self._fetch_command_pages(run_id, limit, writer), request.offset, _COMMAND_BACKEND_MAX
        )
        shaped = [{key: row[key] for key in _COMMAND_FIELDS if row.get(key) is not None}
                  for row in rows if isinstance(row, dict)]  # fmt: skip
        return _ViewData(payload=writer or {}, rows=shaped, rows_key="commands", more_beyond=more,
                         missing=[MissingMarker.COMMANDS_BEYOND_WALK_BOUND] if capped else [])  # fmt: skip

    def _fetch_command_pages(self, run_id: str, limit: int, writer: dict[str, Any] | None = None) -> list[dict]:
        """`limit` command rows by seq, following the route's `after=` cursor (one walk from the first, never kept: a
        kept cursor would resume a later view mid-data). An empty page ends it even with a cursor. `writer`: filled from the first route page,
        the only one that asks `?with=writer` (each ask is two lease reads)."""
        rows: list[dict] = []
        after: int | None = None
        while len(rows) < limit:
            parts = (CommandListPart.WRITER,) if writer is not None and after is None else ()
            page = self.source.run_commands(run_id, after=after, limit=min(_COMMAND_ROUTE_PAGE, limit - len(rows)),
                                            parts=parts)  # fmt: skip
            if writer is not None and parts:
                writer.update({key: page[key] for key in _COMMAND_WRITER_FIELDS if page.get(key) is not None})
            items = list(page.get("commands") or [])
            rows.extend(items)
            after = page.get("next_after")
            if after is None or not items:
                break
        return rows[:limit]

    def _build_run_edits_view(self, entity: dict, request: _Req) -> _ViewData:
        """The run's edits, newest first. A curve an edit rescaled, shifted or cut reads as what the run
        logged unless the agent sees the edit; a `reverted` row is one that was undone."""
        rows = [
            {key: row[key] for key in _EDIT_FIELDS if row.get(key) is not None}
            for row in self.source.run_edits(str(entity["id"]))
            if isinstance(row, dict)
        ]
        return _ViewData(rows=rows, rows_key="edits")

    def _view_run_diff(self, entity: dict, request: _Req) -> _ViewData:
        """One trial's begin/end filesystem diff: the CHANGED paths as rows,
        whole-scan `counts` in the fixed payload.

        ONE route page per call, read from the route's own path cursor: the
        next cursor names the last path SENT (`resume_key`), so a continuation
        asks the route for the paths after it. Re-walking from the first path
        and skipping the ones already sent re-read the trial's manifests from
        storage once per page, and every changed path stays reachable without a
        walk bound. `view_options.path_prefix` narrows server-side."""
        trial = request.filters.get("trial")
        if not isinstance(trial, str) or not trial.strip():
            raise errors.ValidationError(
                'view="diff" needs view_options.trial: the trial (attempt) whose '
                "sandbox filesystem to diff. It is `meta.sandbox_state.attempt_ref` "
                'on the run\'s sandbox-state files, which view="artifacts" lists.',
                status=422,
            )
        path_prefix = request.filters.get("path_prefix")
        if path_prefix is not None and not isinstance(path_prefix, str):
            raise errors.ValidationError("view_options.path_prefix must be a string", status=422)
        page = self.source.run_sandbox_diff(
            str(entity["id"]),
            trial=trial,
            path_prefix=path_prefix,
            cursor=request.after,
            limit=_PAGE_FETCH,
        )
        entries = [e for e in page.get("entries") or [] if isinstance(e, dict)]
        payload: dict[str, Any] = {
            key: page[key]
            for key in ("trial", "compare_mode", "counts", "integrity", "limits")
            if page.get(key)
        }
        payload["filters"] = request.filters
        return _ViewData(
            payload=payload,
            rows=[{k: v for k, v in e.items() if v is not None} for e in entries],
            rows_key="entries",
            more_beyond=bool(page.get("next_cursor")) and bool(entries),
            resume_key="path",
        )

    def _view_experiment_reproduce(self, entity: dict, request: _Req) -> _ViewData:
        """Per-run reproduction summaries across the experiment — a MAP, not N full
        assemblies. Each summary carries a ``reproduce_url`` for drill-down (via
        ``get_entity(view="reproduce")`` on the run), so this stays one cheap read
        regardless of run count. ``view_options={"version": N}`` pins against a frozen
        experiment_versions manifest; omitted reads live rows.

        Atomic + overflow-reported like the run view: the summaries are compact by
        construction, so this fits for any real experiment — and if it ever does not,
        ``get_entity`` reports ``token_budget_exceeded`` rather than dropping runs
        (a map with runs missing is a map that lies about which runs exist)."""
        version = request.filters.get("version")
        record = self.source.experiment_reproduce(
            str(entity["id"]), version=int(version) if version is not None else None
        )
        return _ViewData(payload=add_status_labels(record))
