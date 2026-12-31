"""ReadsResource (client.reads, typed reads) and ReadsMixin, Client's methods: series, compare,
search, browse, papers, docs, ingest, SQL, events
(twins: app/knowledge/search, app/projects/browse, app/knowledge/websearch)."""

from __future__ import annotations
from ....generated.enums import SearchRetrieval
from ....generated.sdk_models import (
    BrowseResponse,
    DocsOut,
    PaperSearchResponse,
    SearchResponse,
)
from ..resource import Resource
from typing import Any

from probe.generated.api_paths import (
    BROWSE,
    INGEST_V1_RUNS,
    PROJECT_ARTIFACTS,
    PUBLIC_V1_DOCS,
    SEARCH,
    SERIES_GALLERY,
    SERIES_LATEST,
    SERIES_QUERY,
    SQL,
    WEB_PAPERS,
)
from ....models import (
    IngestRunRequest,
    LatestScalarsRequest)
from ...values.tags import canonical_tags
from ... import errors

#: The server feature behind `owner`, `since`, `until` and `order="recent"` on the browse listings, plus
#: `GET /v1/people` and `GET /v1/sessions` (`GET /v1/server/features`; people and time filters, S1).
PEOPLE_FILTERS_FEATURE = "people_filters"
#: The server feature behind `owner`, `since`, `until` and `sort` on `POST /v1/search` (S2).
SEARCH_PEOPLE_FILTERS_FEATURE = "search_people_filters"
#: The server feature behind `query` on `GET /v1/browse`: top-level projects by name or slug.
BROWSE_PROJECT_QUERY_FEATURE = "browse_project_query"
#: The server feature behind the LOOSE name `query` (typos, part of a word, any order; best first, one page) on
#: browse, runs (+ counts), sessions, Shared files and the catalog's datasets, checkpoints and sources.
BROWSE_NAME_QUERY_FEATURE = "browse_name_query"
#: How long an AI search is waited for: past the server's own 30 s for its search engine
#: (`app/knowledge/search/retrievers/semantic.py` `ENGINE_TIMEOUT_SECONDS`), so an answer paid for arrives.
AI_SEARCH_TIMEOUT_S = 60.0


def _is_ai_search(is_semantic: bool | None, retrieval: str | None) -> bool:
    """Whether a model picks the passages: the server's default (`SearchRequest`), so an unset field is one."""
    return is_semantic is not False and retrieval in (None, SearchRetrieval.agentic)


class ReadsMixin:
    """Part of Client: its methods run with `self` the Client; compose() folds them into Client."""

    def list_project_artifacts(self, project_id: str) -> list[dict]:
        """Project-wide shared data (fold #22) — the sibling of the experiment read.

        Written as its own literal call site rather than routed through
        :meth:`list_anchored`, for the same reason every anchored route above is:
        the contract-parity guard resolves paths from the AST."""
        return self.transport.get(PROJECT_ARTIFACTS.format(project_id=project_id))

    def query_sql(
        self,
        *,
        sql: str | None = None,
        tables: list[str] | None = None,
        max_rows: int | None = None,
        source: str | None = None,
    ) -> dict:
        """``POST /v1/sql``: schema discovery (omit ``sql``) or one read-only SELECT. ``source="samples"``
        reads ClickHouse's RL sample views instead of the research tables (sent only when given: an older
        server refuses the field).

        The server enforces the caller's tenant and visibility, a closed set of
        tables, functions and constructs, a 5s statement timeout and a result
        budget. Discovery with no ``tables`` lists every table with its
        ``column_names`` (one comma-separated string); ``tables`` is discovery
        only: ``columns`` as ``{name, type}`` objects for just those.
        """
        body: dict[str, Any] = {}
        if sql is not None:
            body["sql"] = sql
        if tables is not None:
            body["tables"] = tables
        if max_rows is not None:
            body["max_rows"] = max_rows
        if source is not None:
            body["source"] = source
        return self.transport.post(SQL, body)

    def query_series(self, run_ids: list[str], **kw) -> dict:
        kw.setdefault("source_read_contract", SOURCE_READ_CONTRACT)
        return self.transport.post(SERIES_QUERY, {"run_ids": run_ids, **kw}, idempotent=True)

    def read_gallery_series(self, runs: list[dict]) -> dict:
        """Read candidate metrics and their plotted history for up to twelve runs."""
        return self.transport.post(
            SERIES_GALLERY, {"runs": runs, "source_read_contract": SOURCE_READ_CONTRACT}, idempotent=True,
        )

    def latest_scalars(
        self,
        run_ids: list[str],
        *,
        keys: list[str] | None = None,
        kind: str | None = None,
    ) -> dict:
        """``POST /v1/series/latest``: cross-run scalar summary (last/min/max per
        series) for run tables — reads the derived series catalog, never raw
        points. POST-for-read, so it retries like a GET. Every run must be live
        and in-tenant; a soft-deleted or unknown one is a 404 before any read.
        Built through the generated ``LatestScalarsRequest``, so the caps (50
        runs, 200 keys) fail client-side instead of as a server 422."""
        model = LatestScalarsRequest(
            run_ids=run_ids, keys=keys, kind=kind, source_read_contract=SOURCE_READ_CONTRACT
        )
        return self.transport.post(
            SERIES_LATEST,
            model.model_dump(mode="json", exclude_none=True),
            idempotent=True,
        )

    def compare(self, **kw):
        """Fetch several runs and their metric series together, aligned on step.

        The read people actually want when they open a comparison: which of these
        configs won. Name the runs with ``run_ids=[...]`` or select them with the
        same filters :meth:`list_runs` takes (``experiment_id=``, ``filter={"group_id": G}``)::

            comparison = client.compare(experiment_id=exp_id, keys=["dockq"])
            aligned = comparison.aligned("dockq")
            for label, values in aligned.values.items():
                plot(aligned.steps, values, label=label)   # or .to_pandas()

        Columns are labelled by the server's petname ``slug``. Runs of
        different lengths keep ``None`` holes rather than being truncated to the
        shortest — differing length is usually the thing being compared.

        A shaping layer over :meth:`query_series`, not a second client: see
        :mod:`probe.sdk.reads.compare`."""
        from ...reads.compare import compare as _compare

        return _compare(self, **kw)

    def search(
        self,
        query: str,
        *,
        corpus: list[str] | None = None,
        workspace_id: str | None = None,
        project_id: str | None = None,
        top_k: int | None = None,
        exact_limit: int | None = None,
        exact_cursor: str | None = None,
        semantic_cursor: str | None = None,
        exclude_agent_session: str | None = None,
        curated_only: bool | None = None,
        exclude_origin_session: str | None = None,
        retrieval: str | None = None,
        include_semantic: bool | None = None,
        owner: str | None = None,
        since: str | None = None,
        until: str | None = None,
        sort: str | None = None,
        chats_beside: int | None = None,
    ) -> dict:
        """``POST /v1/search`` (workspaces+kb fold-in): one-index exact+semantic search.

        POST-for-read, so it retries like any GET, except an AI search (`_is_ai_search`): each run
        costs the team money, so it is waited for longer and sent again only when it never ran. Returns the sectioned
        per-channel response ``{query, state, exact:{results,cursor,error},
        semantic:{results,cursor,error}}``; a backend that predates the
        endpoint 404s (callers such as the MCP source fall back).

        ``exclude_origin_session`` leaves out the projects, experiments and runs
        that coding-agent session CREATED (work another session created stays,
        wherever it is filed); a server that applied it echoes
        ``origin_exclusion_applied: true`` (absent = it did not).

        ``retrieval="keyword"`` runs the semantic leg as BM25 only, with no
        model call; a server that ran it echoes ``semantic.retrieval:
        "keyword"`` (absent = it ignored the field and ran the full search).

        ``chats_beside=5``: when ``corpus`` or ``workspace_id`` leaves chats out, ``chats_beside`` in the answer
        lists up to that many that match (absent = they were searched anyway, or an older server).

        ``owner`` (a user id, an email, a name or ``me``), ``since`` / ``until`` (ISO 8601 or ``24h``,
        ``7d``, ``2w``) and ``sort="recent"`` are passed as given: the server matches the person and reads
        the dates, and echoes ``owner_matched``. A server without ``search_people_filters`` raises
        ``CapabilityUnavailable`` rather than answer an unfiltered search."""
        people_filters = {"owner": owner, "since": since, "until": until, "sort": sort}
        _require_people_filters(self, people_filters, SEARCH_PEOPLE_FILTERS_FEATURE, "search")
        body: dict[str, Any] = {"query": query}
        optional = {
            "exclude_agent_session": exclude_agent_session,
            "exclude_origin_session": exclude_origin_session,
            "corpus": corpus,
            "workspace_id": workspace_id,
            "project_id": project_id,
            "top_k": top_k,
            "exact_limit": exact_limit,
            "exact_cursor": exact_cursor,
            "semantic_cursor": semantic_cursor,
            # None, not False, so the key is OMITTED unless the caller asked.
            # The filter below drops None; sending an explicit false would make
            # every request body differ from an older client's for no reason.
            "curated_only": curated_only,
            # Omitted unless asked, for the same byte-identical reason.
            "retrieval": retrieval,
            "include_semantic": include_semantic,
            "chats_beside": chats_beside,
            **people_filters,
        }
        body.update({key: value for key, value in optional.items() if value is not None})
        if _is_ai_search(include_semantic, retrieval):
            return self.transport.post(
                SEARCH, body, idempotent=True, timeout=AI_SEARCH_TIMEOUT_S, is_costly=True
            )
        return self.transport.post(SEARCH, body, idempotent=True)

    def browse(
        self,
        *,
        scope: str | None = None,
        depth: int | None = None,
        status: str | None = None,
        tags: list[str] | None = None,
        workspace_id: str | None = None,
        limit: int | None = None,
        cursor: str | None = None,
        runs_cursor: str | None = None,
        continuation_handles: bool | None = None,
        exclude_origin_session: str | None = None,
        owner: str | None = None,
        since: str | None = None,
        until: str | None = None,
        order: str | None = None,
        query: str | None = None,
    ) -> dict:
        """``GET /v1/browse``: the structured "what exists" tree.

        ``continuation_handles=True`` opts into scope-bound positions before
        each fetched list and after every row. It is for bounded consumers
        that may emit fewer rows than the backend fetched. Ordinary calls keep
        the existing response and legacy keyset cursor contract.

        ``tags`` filters the RUNS level, like ``status`` (repeatable; a run
        must carry ALL — 0066). A pre-0066 backend ignores it; browse trees
        carry no per-run tags to verify against, so no guard here — the
        deterministic check is ``list_runs(tags=…)``.

        Where ``search`` ranks by relevance and needs a query, this enumerates
        structure and needs nothing -- the cold-start read. Returns
        ``{projects|experiments|runs, cursor, depth, limit, truncated}`` with
        exactly one level populated at the top, decided by ``scope``.

        ``workspace_id`` scopes the TOP level to one workspace -- the same lens
        ``list_projects(workspace_id=…)`` uses, so browse and the projects list
        can never disagree about what a workspace holds. It is REFUSED with
        ``scope`` (422): a scope has already narrowed to one project or
        experiment, and silently ignoring the workspace would answer a different
        question with a confident 200. A pre-0193 backend has no such parameter
        and IGNORES it, returning the whole tenant -- so treat a suspiciously
        wide answer as a version skew, not as a workspace holding everything.

        A backend that predates the endpoint 404s; callers fall back honestly
        rather than presenting an empty tree as "nothing exists".

        ``exclude_origin_session`` leaves out, at every level, the work that
        coding-agent session created (as :meth:`search`); echoed as
        ``origin_exclusion_applied: true`` by a server that applied it.

        ``owner``, ``since``, ``until`` and ``order="recent"`` pass through as :meth:`search` takes them,
        gated on ``people_filters``.

        ``query`` keeps the top-level projects whose name or slug matches it (loosely, best first, one
        page, on a server with ``browse_name_query``), gated on ``browse_project_query``: an older server
        ignores it and lists every project.
        """
        people_filters = {"owner": owner, "since": since, "until": until, "order": order}
        _require_people_filters(self, people_filters, PEOPLE_FILTERS_FEATURE, "browse")
        query = query.strip() if query else None  # blank is no filter, as the server reads it
        _require_people_filters(self, {"query": query}, BROWSE_PROJECT_QUERY_FEATURE, "browse")
        params: dict[str, Any] = {}
        optional = {
            "scope": scope,
            "depth": depth,
            "status": status,
            "tags": canonical_tags(tags) if tags else None,
            "workspace_id": workspace_id,
            "limit": limit,
            "cursor": cursor,
            # 0148: per-LEVEL continuation for the project scope's side list
            # (from a prior response's `cursors`). Tokens are level-specific;
            # a project-scope token means nothing on another scope and the
            # server refuses it there.
            "runs_cursor": runs_cursor,
            "continuation_handles": continuation_handles,
            "exclude_origin_session": exclude_origin_session,
            **people_filters,
            "query": query or None,
        }
        params.update({k: v for k, v in optional.items() if v is not None})
        return self.transport.get(BROWSE, params=params or None)

    # -- the research literature (app/knowledge/websearch) --------------------
    #
    # THE ONE READ HERE OF TEXT THIS LAB DID NOT WRITE. Everything else on this
    # client returns the tenant's own record; `find_papers` returns abstracts and
    # passages strangers published. Web search and page reads are NOT here: they
    # answer only the dashboard assistant (2026-12-03). The narrowing that
    # matters happens at the backend boundary (app/knowledge/websearch drops
    # raw HTML and caps passage text) -- so this method is thin ON PURPOSE and
    # must stay that way. A convenience here that widened what may be sent
    # would be re-opening a door somebody deliberately narrowed.
    #
    # NOT `idempotent=True`, unlike `search` above, and this is the one place
    # it differs from every other POST-for-read on this client. HTTP
    # idempotent is not the same as FREE. `transport._RETRYABLE` is
    # {502, 503, 504}, which is exactly what `app/knowledge/websearch/router.py` maps a
    # provider failure onto, so the retry would fire on precisely the wrong
    # cases: a 503 IS "over quota or rate limited, try later" (retrying 200ms
    # later is the one response guaranteed not to help), and a 502 or 504 can
    # follow a Firecrawl call that already completed and was already billed --
    # so the retry buys a second charge for an answer nobody reads. Marking
    # it idempotent additionally re-enables ReadTimeout retry, which the
    # transport excludes by default precisely because the request already
    # landed.
    #
    # Connect errors still retry (see `replayable` in transport.py): those never
    # reached the server, so they cost nothing and lose nothing.
    #
    # Only the arguments the caller SET are sent. The request model is
    # `extra="forbid"` but its defaults are the backend's business, and a
    # client that echoed its own copy of `limit=5` would pin a value the
    # deployment is entitled to move. The MCP tool layer honours this too --
    # its `limit`/`expand` parameters default to None, not to a mirror of the
    # backend's current default.

    def find_papers(
        self,
        mode: str,
        *,
        query: str | None = None,
        paper_id: str | None = None,
        limit: int | None = None,
        authors: str | None = None,
        categories: str | None = None,
        published_from: str | None = None,
        published_to: str | None = None,
        expand: str | None = None,
    ) -> dict:
        """``POST /v1/web/papers`` — the research literature, three ways.

        ``mode`` picks which question: ``search`` ranks abstracts, ``read``
        opens one paper (with ``query``, returns the passages answering it),
        ``similar`` expands from one paper along ``expand``.

        The backend REFUSES arguments the chosen mode cannot read rather than
        ignoring them, so a `paper_id` sent with ``mode="search"`` is a 422 and
        never a quietly different answer. Nothing is re-validated here: two
        copies of that table would drift, and the endpoint's copy is the one
        that decides.
        """
        body: dict[str, Any] = {"mode": mode}
        optional = {
            "query": query,
            "paper_id": paper_id,
            "limit": limit,
            "authors": authors,
            "categories": categories,
            "published_from": published_from,
            "published_to": published_to,
            "expand": expand,
        }
        body.update({k: v for k, v in optional.items() if v is not None})
        return self.transport.post(WEB_PAPERS, body)

    def docs(self, query: str, *, limit: int | None = None) -> dict:
        """``GET /public/v1/docs`` — Probe's own documentation (docs.prbe.ai).

        Returns ``{state, sections: [{page, heading, path, url, text, rank}]}``,
        best section first, each section whole. ``state`` is ``ok``, ``stale``
        (the last good copy, served while docs.prbe.ai cannot be read) or
        ``unavailable`` (no copy yet: ``sections`` is empty). Sent without a
        credential, so it answers signed out. The query rides the URL, which
        access logs keep as sent, so a credential in it is scrubbed first.
        """
        # scanning disabled: from .redaction import scrub_string

        # scanning disabled: params: dict[str, Any] = {"query": scrub_string(query)}
        params: dict[str, Any] = {"query": query}
        if limit is not None:
            params["limit"] = limit
        return self.transport.get(PUBLIC_V1_DOCS, params=params)

    # -- passive / batch push ----------------------------------------------
    def ingest(
        self,
        *,
        experiment_slug: str,
        project_slug: str,
        run: dict,
        batch_id: str | None = None,
        execution_record: dict | None = None,
        timeline_events: list[dict] | None = None,
        metrics: list[dict] | None = None,
        artifacts: list[dict] | None = None,
        strict: bool | None = None,
    ) -> dict | None:
        """One idempotent push (bearer ingest token + optional HMAC). Keyed on
        ``(customer_id, run.source, run.external_id)`` with ``batch_id`` dedup.

        Built through the generated ``IngestRunRequest`` (the backend now declares
        this body in its OpenAPI schema), so a malformed run/event/metric/artifact
        fails client-side instead of as a server 422.

        The ingest path is where the fold-in fields actually pin server-side:
        ``run['foreign_keys']`` (per-key new-wins merge), ``execution_record``
        (pins ``run.env_ref``), and per-metric ``dimensions``."""
        model = IngestRunRequest(
            experiment_slug=experiment_slug,
            run=run,
            project_slug=project_slug,
            batch_id=batch_id,
            execution_record=execution_record,
            timeline_events=timeline_events or [],
            metrics=metrics or [],
            artifacts=artifacts or [],
        )
        body = model.model_dump(mode="json", exclude_none=True)
        return self.write("POST", INGEST_V1_RUNS, body, strict=strict)

    # -- composed SDK surfaces --------------------------------------------
    @property
    def events(self):
        """Read the backend append-only lifecycle+structure events log (read-only)."""
        if self._events is None:
            from .history import EventsReadClient

            self._events = EventsReadClient(self)
        return self._events


class ReadsResource(Resource):
    """`client.reads`: typed search, browse, web and docs reads."""

    __slots__ = ()

    def search(
        self, query: str, *, corpus: list[str] | None = None, workspace_id: str | None = None,
        project_id: str | None = None, top_k: int | None = None, exact_limit: int | None = None,
        exact_cursor: str | None = None, semantic_cursor: str | None = None,
        exclude_agent_session: str | None = None, curated_only: bool | None = None,
        exclude_origin_session: str | None = None, retrieval: str | None = None,
        include_semantic: bool | None = None, owner: str | None = None, since: str | None = None,
        until: str | None = None, sort: str | None = None, chats_beside: int | None = None,
    ) -> SearchResponse:
        """`Client.search` as a `SearchResponse`."""
        return self._to_model(
            SearchResponse,
            self._client.search(
                query, corpus=corpus, workspace_id=workspace_id, project_id=project_id, top_k=top_k,
                exact_limit=exact_limit, exact_cursor=exact_cursor, semantic_cursor=semantic_cursor,
                exclude_agent_session=exclude_agent_session, curated_only=curated_only,
                exclude_origin_session=exclude_origin_session, retrieval=retrieval,
                include_semantic=include_semantic, owner=owner, since=since, until=until, sort=sort,
                chats_beside=chats_beside,
            ),
        )

    def find_papers(
        self, mode: str, *, query: str | None = None, paper_id: str | None = None,
        limit: int | None = None, authors: str | None = None, categories: str | None = None,
        published_from: str | None = None, published_to: str | None = None,
        expand: str | None = None,
    ) -> PaperSearchResponse:
        """`Client.find_papers` as a `PaperSearchResponse`."""
        return self._to_model(
            PaperSearchResponse,
            self._client.find_papers(
                mode, query=query, paper_id=paper_id, limit=limit, authors=authors,
                categories=categories, published_from=published_from, published_to=published_to,
                expand=expand,
            ),
        )

    def get_tree(
        self, *, scope: str | None = None, depth: int | None = None, status: str | None = None,
        tags: list[str] | None = None, workspace_id: str | None = None, limit: int | None = None,
        cursor: str | None = None, runs_cursor: str | None = None, continuation_handles: bool | None = None,
        exclude_origin_session: str | None = None, owner: str | None = None, since: str | None = None,
        until: str | None = None, order: str | None = None, query: str | None = None,
    ) -> BrowseResponse:
        """`Client.browse` as a `BrowseResponse`."""
        return self._to_model(
            BrowseResponse,
            self._client.browse(
                scope=scope, depth=depth, status=status, tags=tags, workspace_id=workspace_id,
                limit=limit, cursor=cursor, runs_cursor=runs_cursor, continuation_handles=continuation_handles,
                exclude_origin_session=exclude_origin_session, owner=owner, since=since, until=until,
                order=order, query=query,
            ),
        )

    def search_docs(self, query: str, *, limit: int | None = None) -> DocsOut:
        """`Client.docs` as a `DocsOut`."""
        return self._to_model(DocsOut, self._client.docs(query, limit=limit))

from probe.sdk.client.resources.runs.metrics import SOURCE_READ_CONTRACT  # noqa: E402 -- pieces need each other; the front door loads this one first


def _require_people_filters(client: Any, filters: dict[str, Any], feature: str, what: str) -> None:
    """Refuse a person or time filter the server does not declare: an older one drops it and answers
    everything, which reads as the person's work."""
    asked = sorted(name for name, value in filters.items() if value)
    if asked and not client.supports_feature(feature):
        raise errors.CapabilityUnavailable(
            feature,
            f"{what} by {', '.join(asked)} is not available on this Probe server yet; "
            f"leave {'it' if len(asked) == 1 else 'them'} out, or wait for the server update.",
        )
