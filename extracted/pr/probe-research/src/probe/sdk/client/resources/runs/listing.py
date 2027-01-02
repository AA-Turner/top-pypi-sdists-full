"""RunListingMixin, Client's methods: list and move runs and their artifacts across experiments and
projects (twins: app/runs, app/files/artifacts)."""

from __future__ import annotations

import json
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from probe.generated.api_paths import (
    ARTIFACT_MOVE,
    PROJECT_EXPERIMENT_ARTIFACTS,
    RUNS,
    RUNS_COUNTS,
    RUN_ARTIFACTS,
)

from .... import errors
from ....artifact.listing import read_artifact_rows
from ....values.tags import canonical_tags
from ....delivery.transport.pages import iter_pages
from ....delivery.transport.transport import Page
from probe.sdk.routes import WriteOp, path_for
from probe.sdk.client.resources.runs.ordering import (
    DEFAULT_ORDER, OrderField, RunOrder, get_creation_key, parse_run_order, sort_runs,
)


#: Rows per request when walking every run: the server's page cap (`app/core/http/pagination.py`).
RUN_PAGE_LIMIT = 200
#: The server feature behind `filter=`, `order=` and `latest_metrics=` (`GET /v1/server/features`).
RUN_LIST_QUERY_FEATURE = "run_list_query"
_VIEWS = ("full", "light")
#: `order="recent"`: newest activity first, a people-and-time-filters order (`people_filters`, not `run_list_query`).
RECENT_ORDER = "recent"
#: `latest_metrics=["*"]`: the page's key metrics (each run's project pins, else its run type's defaults).
KEY_METRICS = "*"
#: Where `GET /v1/runs` names the keys `*` resolved to, as a JSON list (the body is the bare list of rows).
LATEST_METRICS_KEYS_HEADER = "X-Probe-Latest-Metrics-Keys"


@dataclass
class RunsPage(Page):
    """A `GET /v1/runs` page, plus the keys `latest_metrics=["*"]` resolved to: None when `*` was not asked
    (or the server did not say), [] when the page has no key metrics."""

    latest_metrics_keys: list[str] | None = None


def _get_resolved_keys(headers: Mapping[str, str]) -> list[str] | None:
    """The header's keys, or None when it is absent or not a JSON list of strings."""
    raw = headers.get(LATEST_METRICS_KEYS_HEADER)
    if raw is None:
        return None
    try:
        keys = json.loads(raw)
    except ValueError:
        return None
    return keys if isinstance(keys, list) and all(isinstance(key, str) for key in keys) else None


class RunListingMixin:
    """Part of Client: its methods run with `self` the Client; compose() folds them into Client."""

    def move_run(
        self,
        run_id: str,
        *,
        project_id: str | None = None,
        experiment_id: str | None = None,
        group_id: str | None = None,
        can_queue: bool = False,
    ) -> dict | None:
        """PATCH /v1/runs/{id} with a new home: move a run to another project or experiment.

        Exactly one of ``project_id`` (a project to file the run in directly)
        and ``experiment_id`` (an experiment's uuid; the run lands in it, under
        the project the experiment is filed in) names the target; ``group_id``
        must be a sweep group inside that experiment. The server moves the run
        in one transaction and re-indexes it. An experiment goes to the server
        as ``experiment_id`` (server X21b), never as ``project_id`` -- that
        addresses the experiment as a project, the door R6 removes.

        The answer must SHOW the run in its new home. A server that predates
        filing (or, for ``experiment_id``, X21b) ignores the field and answers
        200 with the run where it was, so a move that did nothing would read as
        done; that is refused (``CapabilityUnavailable``).

        A run moved into an EXPERIMENT answers with the experiment in
        ``experiment_id`` and its project (the run's home) in ``project_id``.

        ``can_queue``: as `update_run`'s; a queued move returns None, unchecked until it lands."""
        if (project_id is None) == (experiment_id is None):
            raise ValueError("move_run needs exactly one of project_id and experiment_id")
        if experiment_id is not None:
            if not _is_uuid(str(experiment_id)):
                raise ValueError("move_run's experiment_id is the experiment's uuid")
            body: dict = {"experiment_id": str(experiment_id)}
        else:
            body = {"project_id": project_id}
        if group_id is not None:
            body["group_id"] = group_id
        if can_queue:
            row = self.write("PATCH", path_for(WriteOp.RUN_PATCH, run_id), body)
            if row is None:
                return None
        else:
            row = self.transport.patch(path_for(WriteOp.RUN_PATCH, run_id), body)
        row = row if isinstance(row, dict) else {}
        if experiment_id is not None:
            landed = _same_id(row.get("experiment_id"), experiment_id)
        else:
            landed = _same_id(row.get("project_id"), project_id) or _same_id(
                row.get("experiment_id"), project_id
            )
        if not landed or (group_id is not None and not _same_id(row.get("group_id"), group_id)):
            raise errors.CapabilityUnavailable(
                "run_filing",
                "this server cannot file runs this way yet: it answered the move with the run "
                "where it was. Upgrade the backend before filing runs.",
            )
        return row

    def list_runs(
        self,
        *,
        experiment_id: str | None = None,
        project_id: str | None = None,
        direct: bool = False,
        tags: list[str] | None = None,
        status: str | None = None,
        active: bool = False,
        name: str | None = None,
        foreign_key: str | None = None,
        created_by_kind: str | None = None,
        exclude_origin_session: str | None = None,
        include_lineage_descendants: bool = False,
        filter: Mapping[str, Any] | None = None,  # noqa: A002 -- the route's own name, as W&B's `filters`
        order: str | None = None,
        latest_metrics: Sequence[str] | None = None,
        view: str | None = None,
        limit: int | None = None,
        cursor: str | None = None,
        owner: str | None = None,
        since: str | None = None,
        until: str | None = None,
        query: str | None = None,
    ) -> RunsPage:
        """One page of ``GET /v1/runs``, newest first. ``project_id`` returns ALL the project's runs --
        project-direct AND experiment-attached (0054); ``direct=True`` narrows to experiment-less runs.

        ``filter`` is a dict of clauses, ANDed, sent as JSON (``{"config.lr": {"$gt": 1e-3}, "metric.loss":
        {"$lt": 0.5}}``; grammar: the server's ``app/runs/listing/DESIGN.md``, which answers a bad one with a
        422). ``order`` is ``-created_at`` unless given. ``updated_at``, ``steps``, ``duration_s`` and, in one project or
        experiment, ``metric.<key>`` page by cursor too; ``name``, ``config.<path>`` and the others answer ONE page of up
        to ``limit`` runs and no cursor (``iter_runs`` sorts every run). ``latest_metrics``
        (up to 50 keys) adds each row's final values; ``["*"]`` (``KEY_METRICS``) asks for the page's key metrics
        and the page's ``latest_metrics_keys`` names the keys that resolved to. ``view="light"`` leaves config, metadata, notes,
        description, foreign keys and summary off the rows. A server without these (``run_list_query``)
        raises ``CapabilityUnavailable`` rather than answer an unfiltered list.

        ``owner`` (a user id, an email, a name or ``me``), ``since`` / ``until`` (ISO 8601 or ``24h``,
        ``7d``, ``2w``) and ``order="recent"`` pass as given; the server reads them (``people_filters``).

        ``query`` matches run names and slugs LOOSELY (typos, part of a word, any order), best first, one page
        and no cursor (``browse_name_query``); ``name`` stays the exact lookup a ``name:`` ref resolves by."""
        parameters = self._build_runs_query(
            experiment_id=experiment_id, project_id=project_id, direct=direct, tags=tags, status=status,
            active=active, name=name, foreign_key=foreign_key, created_by_kind=created_by_kind,
            exclude_origin_session=exclude_origin_session, include_lineage_descendants=include_lineage_descendants,
            filter=filter, order=order, latest_metrics=latest_metrics, view=view,
            owner=owner, since=since, until=until, name_query=query,
        )
        if limit is not None:
            parameters["limit"] = limit
        if cursor:
            parameters["cursor"] = cursor
        page = self.transport.get_page(RUNS, params=parameters or None)
        self._check_run_rows(page.items, parameters)
        return RunsPage(
            items=page.items, next_cursor=page.next_cursor, headers=page.headers,
            latest_metrics_keys=_get_resolved_keys(page.headers),
        )

    def iter_runs(
        self,
        *,
        experiment_id: str | None = None,
        project_id: str | None = None,
        direct: bool = False,
        tags: list[str] | None = None,
        status: str | None = None,
        active: bool = False,
        name: str | None = None,
        foreign_key: str | None = None,
        created_by_kind: str | None = None,
        exclude_origin_session: str | None = None,
        include_lineage_descendants: bool = False,
        filter: Mapping[str, Any] | None = None,  # noqa: A002 -- as `list_runs`
        order: str | None = None,
        latest_metrics: Sequence[str] | None = None,
        view: str | None = None,
        limit: int | None = None,
        owner: str | None = None,
        since: str | None = None,
        until: str | None = None,
        query: str | None = None,
    ) -> Iterator[dict]:
        """Every run `list_runs` would list with these filters, page after page (200 a page unless ``limit``
        says otherwise), each page checked as `list_runs` checks it.

        Creation orders can stream. Activity can move between pages, so other orders need a local
        sort (no value last, ``id`` breaks ties), which loads every matching row before yielding the
        first (``view="light"`` keeps that small). A
        ``metric.<key>`` order asks for that key in ``latest_metrics``, so each row carries the value it
        sorted by; a ``config.<path>`` order reads full rows, since light ones carry no config.

        ``query`` (a loose name match) has no second page: more matches than the one page holds raise a
        ``RosError`` that says how many there are, rather than pass the best 200 off as every run."""
        run_order = None if order in (None, "", DEFAULT_ORDER) else parse_run_order(order)
        if run_order is not None:
            metric_key = run_order.metric_key
            if metric_key is not None and metric_key not in (latest_metrics or ()):
                latest_metrics = [*(latest_metrics or ()), metric_key]
            if run_order.field is OrderField.CONFIG:
                view = None
        parameters = self._build_runs_query(
            experiment_id=experiment_id, project_id=project_id, direct=direct, tags=tags, status=status,
            active=active, name=name, foreign_key=foreign_key, created_by_kind=created_by_kind,
            exclude_origin_session=exclude_origin_session, include_lineage_descendants=include_lineage_descendants,
            filter=filter, order=None, latest_metrics=latest_metrics, view=view,
            owner=owner, since=since, until=until, name_query=query,
        )
        if "query" in parameters:
            rows = self._read_every_name_match(parameters)
        else:
            page_size = limit or RUN_PAGE_LIMIT
            parameters["limit"] = page_size
            # A wildcard resolves different keys for different page membership. Keep its newest-first walk.
            if (
                run_order is not None
                and run_order.field is OrderField.CREATED_AT
                and page_size <= RUN_PAGE_LIMIT
                and not any(key.strip() == KEY_METRICS for key in latest_metrics or ())
                and self.supports_feature(RUN_LIST_QUERY_FEATURE)
            ):
                yield from self._walk_oldest_first(parameters, run_order)
                return
            rows = self._walk_run_pages(parameters)
        if run_order is None:
            yield from rows
        else:
            yield from sort_runs(rows, run_order)

    def _walk_oldest_first(self, query: dict, order: RunOrder) -> Iterator[dict]:
        """Read up to the initial newest key. New runs arriving during a long export cannot extend it."""
        newest = self.transport.get_page(RUNS, params=query)
        if newest.items and newest.next_cursor:
            ordered = query | {"order": order.field.value}
            first = self.transport.get_page(RUNS, params=ordered)
            if first.next_cursor:
                self._check_run_rows(newest.items, query)
                end = get_creation_key(newest.items[0])
                for row in self._walk_run_pages(ordered, first_page=first):
                    key = get_creation_key(row)
                    if key > end:  # The original newest run may have disappeared.
                        return
                    yield row
                    if key == end:
                        return
                return
        # An older server can rank just one page. Reuse the original page for the complete local sort.
        yield from sort_runs(self._walk_run_pages(query, first_page=newest), order)

    def _walk_run_pages(self, query: dict, *, first_page: Page | None = None) -> Iterator[dict]:
        for row in iter_pages(self.transport, RUNS, query, first_page=first_page):
            self._check_run_rows([row], query)
            yield row

    def _read_every_name_match(self, query: dict) -> Iterator[dict]:
        """The runs a name `query` matches, best first: one page, checked against the count when it came back full."""
        rows = list(self._walk_run_pages(query | {"limit": RUN_PAGE_LIMIT}))
        if len(rows) >= RUN_PAGE_LIMIT:
            asked = {name: value for name, value in query.items() if name not in ("view", "latest_metrics")}
            total = self.transport.get(RUNS_COUNTS, params=asked)["total"]
            if total > len(rows):
                raise errors.RosError(
                    f"{total} runs are named like {query['query']!r}, and a name search lists only the best {len(rows)}; "
                    "add another filter to narrow it"
                )
        return iter(rows)

    def count_runs(
        self,
        *,
        experiment_id: str | None = None,
        project_id: str | None = None,
        direct: bool = False,
        tags: list[str] | None = None,
        status: str | None = None,
        active: bool = False,
        name: str | None = None,
        foreign_key: str | None = None,
        created_by_kind: str | None = None,
        exclude_origin_session: str | None = None,
        include_lineage_descendants: bool = False,
        filter: Mapping[str, Any] | None = None,  # noqa: A002 -- as `list_runs`
        owner: str | None = None,
        since: str | None = None,
        until: str | None = None,
        query: str | None = None,
    ) -> dict:
        """``GET /v1/runs/counts``: ``{total, by_status}`` for the runs `list_runs` lists with these
        filters (``query``: every loose name match, with ``query_note`` when there is none). A server
        without the route answers 404."""
        parameters = self._build_runs_query(
            experiment_id=experiment_id, project_id=project_id, direct=direct, tags=tags, status=status,
            active=active, name=name, foreign_key=foreign_key, created_by_kind=created_by_kind,
            exclude_origin_session=exclude_origin_session, include_lineage_descendants=include_lineage_descendants,
            filter=filter, owner=owner, since=since, until=until, name_query=query,
        )
        return self.transport.get(RUNS_COUNTS, params=parameters or None)

    def _build_runs_query(
        self,
        *,
        filter: Mapping[str, Any] | None = None,  # noqa: A002 -- as `list_runs`
        order: str | None = None,
        latest_metrics: Sequence[str] | None = None,
        view: str | None = None,
        owner: str | None = None,
        since: str | None = None,
        until: str | None = None,
        name_query: str | None = None,
        **flat: Any,
    ) -> dict:
        """The `GET /v1/runs` query for `list_runs`'s keywords: unset ones dropped, booleans as the server
        spells them, tags in canonical form, `filter` as JSON and `latest_metrics` comma-joined. Asks the
        server for `run_list_query` first when `filter`/`order`/`latest_metrics` is set: an older one would
        ignore them and answer every run."""
        query = _build_flat_runs_query(flat)
        if view is not None:
            if view not in _VIEWS:
                raise ValueError(f"view must be one of {', '.join(_VIEWS)}, not {view!r}")
            query["view"] = view
        extra: dict[str, str] = {}
        if filter:
            if not isinstance(filter, Mapping):
                raise TypeError(f"filter is a dict of clauses, not {type(filter).__name__}")
            extra["filter"] = json.dumps(filter, separators=(",", ":"), allow_nan=False)
        # `recent` is a people-and-time-filters order: gated on `people_filters` below, not `run_list_query`.
        if order and order not in (DEFAULT_ORDER, RECENT_ORDER):
            extra["order"] = order
        if latest_metrics:
            if isinstance(latest_metrics, str):
                raise TypeError("latest_metrics is a list of metric keys, not one string")
            keys = list(dict.fromkeys(latest_metrics))
            if any("," in key or not key for key in keys):
                raise ValueError("latest_metrics keys are non-empty and hold no comma (the query joins them by one)")
            extra["latest_metrics"] = ",".join(keys)
        people = {"owner": owner, "since": since, "until": until}
        if order == RECENT_ORDER:
            people["order"] = order
        _require_people_filters(self, people, PEOPLE_FILTERS_FEATURE, "listing runs")
        name_query = name_query.strip() if name_query else None  # blank is no filter, as the server reads it
        # An older server refuses `query` as an unknown param (422): say why instead.
        _require_people_filters(self, {"query": name_query}, BROWSE_NAME_QUERY_FEATURE, "listing runs")
        if extra and not self.supports_feature(RUN_LIST_QUERY_FEATURE):
            raise errors.CapabilityUnavailable(
                RUN_LIST_QUERY_FEATURE,
                f"this Probe server cannot {_describe_asks(extra)} when listing runs yet, and would answer every run "
                "instead; upgrade the server, or list without them.",
            )
        named = {"query": name_query} if name_query else {}
        return query | extra | {name: value for name, value in people.items() if value} | named

    def _check_run_rows(self, rows: list, query: dict) -> None:
        """Refuse rows an older backend sent while ignoring a filter, rather than mislabel them."""
        tags = query.get("tags")
        if tags and rows:
            # Same refuse-rather-than-mislabel contract as the 0054 guard below.
            self._verify_tags_filter(tags, rows, "GET /v1/runs")
        # A pre-0054 backend IGNORES unknown query params and returns the
        # unscoped list — a confident wrong answer presented as project-scoped.
        # Its rows also predate the project_id field, which is how we can tell:
        # refuse rather than mislabel. (An empty page proves nothing and passes.)
        if ("project_id" in query or "direct" in query) and rows and "project_id" not in rows[0]:
            raise errors.NotFoundError(
                "this research-os backend predates GET /v1/runs?project_id= "
                "(0054): it ignored the filter and returned unscoped runs. "
                "Upgrade the backend before relying on project-scoped listings."
            )

    def list_run_artifacts(
        self,
        run_id: str,
        *,
        kind: str | None = None,
        step_from: int | None = None,
        step_to: int | None = None,
        name: str | None = None,
        scope: str | None = None,
        prefix: str | None = None,
        is_kept: bool | None = None,
    ) -> list[dict]:
        """List a run's artifacts, optionally server-filtered by kind and/or an
        inclusive step window — e.g. sandbox states around a collapse:
        ``list_run_artifacts(run_id, kind="sandbox_state", step_from=599, step_to=601)``.
        ``prefix`` keeps one folder of names and everything under it. ``is_kept=True``: only files a secret check
        held and somebody sent anyway, code diffs too: `meta.kept` says why, ``kept_by`` who (a server that
        declares `run_kept_files`; an older one ignores it).

        ``scope`` controls inheritance (default ``own`` = this run only): ``all`` also
        returns the run's experiment- and project-level artifacts, ``inherited`` only
        those parent levels. On a non-``own`` scope each row carries ``source_level`` and
        rows are ordered nearest-wins, so a ``name`` lookup resolves to the closest level."""
        params = {
            key: value
            for key, value in {
                "kind": kind,
                "step_from": step_from,
                "step_to": step_to,
                "name": name,
                "scope": scope,
                "prefix": prefix,
                "kept": is_kept,
            }.items()
            if value is not None
        }
        return read_artifact_rows(
            lambda query: self.transport.request(
                "GET", RUN_ARTIFACTS.format(run_ref=run_id), params=query, idempotent=True
            ),
            params,
        )

    def move_artifact(
        self, artifact_id: str, *, level: str, target_id: str | None = None, can_queue: bool = False
    ) -> dict | None:
        """Move an artifact vertically along its own run->experiment->project chain.

        Promote up (``level`` above the artifact's current anchor) derives the target
        from its chain; demote down needs a ``target_id`` that sits inside the current
        subtree. A file (workspace/shared) or a lateral target is a 422; an identical
        artifact already at the destination is a 409. The artifact keeps its id. ``can_queue``: a send
        Probe did not answer is queued (`Client.write`) and None returned (outbox T9.13)."""
        body: dict = {"level": level}
        if target_id is not None:
            body["target_id"] = target_id
        if can_queue:
            return self.write("POST", ARTIFACT_MOVE.format(artifact_id=artifact_id), body)
        return self.transport.post(ARTIFACT_MOVE.format(artifact_id=artifact_id), body)

    def list_experiment_artifacts(
        self, experiment_id: str, *, project_id: str | None = None
    ) -> list[dict]:
        return self._on_experiment(
            lambda p, e: self.transport.get(PROJECT_EXPERIMENT_ARTIFACTS.format(project_ref=p, experiment_ref=e)),
            experiment_id,
            project_id,
        )


def _build_flat_runs_query(filters: dict) -> dict:
    """The flat `GET /v1/runs` params: unset ones dropped, booleans as `true`, tags in canonical form (as the
    server stores them)."""
    query: dict[str, Any] = {}
    for key, value in filters.items():
        if value is None or value is False:
            continue
        if key == "tags":
            tags = canonical_tags(value) if value else None
            if tags:
                query["tags"] = tags
        elif value is True:
            query[key] = "true"
        else:
            query[key] = value
    return query


def _describe_asks(extra: dict[str, str]) -> str:
    words = {"filter": "filter", "order": "sort", "latest_metrics": "send final metric values"}
    return " or ".join(words[key] for key in extra)


from probe.sdk.client.ids import _is_uuid, _same_id  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.client.resources.reads import (  # noqa: E402 -- pieces need each other; the front door loads this one first
    BROWSE_NAME_QUERY_FEATURE,
    PEOPLE_FILTERS_FEATURE,
    _require_people_filters,
)
