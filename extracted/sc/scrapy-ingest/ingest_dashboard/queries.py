"""Read-only queries for the ingest dashboard (SQL or search)."""

from __future__ import annotations

import json
import threading
from bisect import bisect_right
from datetime import datetime, timezone
from typing import Any

from scrapy_ingest.export.items import _internal_job_pk, _job_id_query, search_job_pk
from scrapy_ingest.jobs.show import (
    _fetchall,
    _KEYS,
    fetch_job,
)
from scrapy_ingest.jobs.sql import jobs_from_clause, jobs_select_sql, spider_name_filter_clause
from scrapy_ingest.utils.metrics import (
    DUPLICATE_ERROR_LOGGERS,
    ERROR_LEVELS,
    SCRAPER_SPIDER_ERROR_MARKER,
    sql_error_requests_clause,
    sql_scraper_spider_error_logs_clause,
    sql_standalone_log_errors_clause,
)

from .serializers import serialize_value

_DASH_KEYS = (
    "total_jobs",
    "running",
    "finished",
    "total_items",
    "total_requests",
    "total_errors",
    "spider_count",
)


def _clamp_page(page: int, page_size: int, *, max_size: int) -> tuple[int, int]:
    page = max(1, page)
    return page, min(max(1, page_size), max_size)


def _serialize_stats_value(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, dict):
        return {str(k): _serialize_stats_value(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_serialize_stats_value(v) for v in value]
    return serialize_value(value)


def _parse_json_obj(raw: Any) -> dict[str, Any] | None:
    if raw is None:
        return None
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except json.JSONDecodeError:
            return None
    if not isinstance(raw, dict):
        return None
    return {str(k): serialize_value(v) for k, v in raw.items()}


def _parse_spider_args(raw: Any) -> dict[str, Any] | None:
    if raw is None:
        return None
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except json.JSONDecodeError:
            return None
    if isinstance(raw, list):
        return {"start_urls": [serialize_value(u) for u in raw]}
    return _parse_json_obj(raw)


def _parse_job_stats(raw: Any) -> dict[str, Any] | None:
    if raw is None:
        return None
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except json.JSONDecodeError:
            return None
    if not isinstance(raw, dict):
        return None
    return {str(k): _serialize_stats_value(v) for k, v in raw.items()}


def _logs_time_column(settings) -> str:
    return (
        "`time`" if getattr(settings, "db_dialect", "postgres") == "mysql" else "time"
    )


def _job_order_sql(settings) -> str:
    dialect = getattr(settings, "db_dialect", "postgres")
    if dialect in ("mysql", "sqlite"):
        return "started_at DESC, id DESC"
    return "started_at DESC NULLS LAST, id DESC"


def _like_pattern(value: str, dialect: str) -> str:
    if dialect == "sqlite":
        return f"%{value}%"
    escaped = value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def _sql_contains_fragment(
    settings, expressions: tuple[str, ...], needle: str | None
) -> tuple[str, list[Any]]:
    text = (needle or "").strip()
    if not text or not expressions:
        return "", []
    dialect = getattr(settings, "db_dialect", "postgres") or "postgres"
    pat = _like_pattern(text, dialect)
    if dialect == "postgres":
        op = " ILIKE %s ESCAPE E'\\\\'"
    else:
        op = " LIKE %s"
    inner = " OR ".join(f"{expr}{op}" for expr in expressions)
    return f" AND ({inner})", [pat] * len(expressions)


def _sql_item_search_fragment(settings, needle: str | None) -> tuple[str, list[Any]]:
    dialect = getattr(settings, "db_dialect", "postgres") or "postgres"
    if dialect == "postgres":
        exprs = ("item::text",)
    elif dialect == "sqlite":
        exprs = ("CAST(item AS TEXT)",)
    else:
        exprs = ("CAST(item AS CHAR)",)
    return _sql_contains_fragment(settings, exprs, needle)


def _sql_log_search_fragment(settings, needle: str | None) -> tuple[str, list[Any]]:
    return _sql_contains_fragment(
        settings,
        ("message", "COALESCE(exception, '')", "logger"),
        needle,
    )


def _search_text_filter(needle: str | None, fields: tuple[str, ...]) -> dict | None:
    text = (needle or "").strip()
    if not text or not fields:
        return None
    from scrapy_ingest.database.search import SearchClient

    return {
        "bool": {
            "should": [SearchClient._wildcard(field, text) for field in fields],
            "minimum_should_match": 1,
        }
    }


def _search_item_text_filter(needle: str | None) -> dict | None:
    text = (needle or "").strip()
    if not text:
        return None
    escaped = (
        text.replace("\\", "\\\\")
        .replace("*", "\\*")
        .replace("?", "\\?")
        .replace('"', '\\"')
    )
    return {
        "query_string": {
            "query": f"*{escaped}*",
            "fields": ["item.*"],
            "analyze_wildcard": True,
            "lenient": True,
            "default_operator": "AND",
        }
    }


def _merge_search_query(base: dict, extra: dict | None) -> dict:
    if not extra:
        return base
    return {"bool": {"must": [base, extra]}}


def _dashboard_sql_list_filters(settings, status=None, spider=None):
    clauses, params = [], []
    if status:
        clauses.append("j.status = %s")
        params.append(status)
    if spider:
        needle = spider.strip()
        if needle:
            dialect = getattr(settings, "db_dialect", "postgres") or "postgres"
            clauses.append(spider_name_filter_clause(settings))
            params.append(_like_pattern(needle, dialect))
    if not clauses:
        return "", ()
    return f" WHERE {' AND '.join(clauses)}", tuple(params)


def _search_query(client, settings, status=None, spider=None) -> dict[str, Any]:
    from scrapy_ingest.database.search_helpers import search_jobs_query

    return search_jobs_query(client, settings, status=status, spider=spider)


def _search_jobs_payload(client, settings, rows):
    names = client.spider_names_by_id(
        settings.db_spiders_table, {d.get("spider_id") for d in rows}
    )
    items = []
    for d in rows:
        norm = _normalize_search_job_row(d)
        row = {k: serialize_value(norm.get(k)) for k in _KEYS if k != "spider_name"}
        row["spider_name"] = names.get(int(norm.get("spider_id") or 0), "")
        items.append(row)
    return items


def _page_payload(items, page, page_size, total):
    pages = max(1, (total + page_size - 1) // page_size) if total else 1
    return {
        "items": items,
        "page": page,
        "page_size": page_size,
        "total": total,
        "pages": pages,
    }


# The activity chart splits a job's runtime into this many equal time slices.
_ACTIVITY_SLICES = 240


def _parse_activity_dt(raw: Any) -> datetime | None:
    if raw is None:
        return None
    if isinstance(raw, datetime):
        return raw if raw.tzinfo else raw.replace(tzinfo=timezone.utc)
    text = str(raw).strip().replace("Z", "+00:00")
    if " " in text and "T" not in text:
        text = text.replace(" ", "T", 1)
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _activity_window(job: dict[str, Any]) -> tuple[datetime | None, float]:
    """Job start and runtime in seconds (measured up to now while the job runs)."""
    t0 = _parse_activity_dt(job.get("started_at"))
    if t0 is None:
        return None, 0.0
    running = (job.get("status") or "").lower() == "running"
    t1 = None if running else _parse_activity_dt(job.get("finished_at"))
    t1 = t1 or datetime.now(timezone.utc)
    return t0, max(1.0, (t1 - t0).total_seconds())


def _search_error_filters(job_query: dict) -> tuple[dict, dict, dict]:
    """Search queries for the three kinds of row behind a job's ``errors_count``:
    failed requests, standalone error logs, and spider-callback error logs."""
    error_level = {"terms": {"level": sorted(ERROR_LEVELS)}}
    scraper = {"terms": {"logger": sorted(DUPLICATE_ERROR_LOGGERS)}}
    requests = {
        "bool": {
            "must": [job_query, {"term": {"success": False}}],
            "must_not": [{"range": {"status_code": {"gte": 400, "lt": 500}}}],
        }
    }
    logs = {"bool": {"must": [job_query, error_level], "must_not": [scraper]}}
    callbacks = {
        "bool": {
            "must": [
                job_query,
                error_level,
                scraper,
                {"match_phrase": {"message": SCRAPER_SPIDER_ERROR_MARKER}},
            ]
        }
    }
    return requests, logs, callbacks


def _search_activity_marks(
    client, index, query, width: float, field: str = "created_at"
) -> list[tuple[Any, int]]:
    from opensearchpy.exceptions import NotFoundError, RequestError

    from scrapy_ingest.database.search import _ignore_cluster_warnings

    body = {
        "size": 0,
        "query": query,
        "aggs": {
            "slices": {
                "date_histogram": {
                    "field": field,
                    "fixed_interval": f"{max(1, round(width * 1000))}ms",
                    "min_doc_count": 1,
                },
                "aggs": {"last": {"max": {"field": field}}},
            }
        },
    }
    try:
        with _ignore_cluster_warnings():
            resp = client._client.search(index=index, body=body)
    except NotFoundError:
        return []
    except RequestError as exc:
        if "index_not_found" in str(exc).lower():
            return []
        raise
    marks = []
    for bucket in resp.get("aggregations", {}).get("slices", {}).get("buckets", []):
        last_ms = (bucket.get("last") or {}).get("value")
        if last_ms is not None:
            last = datetime.fromtimestamp(last_ms / 1000, tz=timezone.utc)
            marks.append((last, int(bucket.get("doc_count") or 0)))
    return marks


def _running_totals(
    marks: list[tuple[Any, int]], t0: datetime, duration: float
) -> tuple[list[float], list[int]]:
    """Seconds from job start of each mark, and the rows stored up to it."""
    steps = []
    for raw, count in marks:
        dt = _parse_activity_dt(raw)
        if dt is None:
            continue
        sec = (dt - t0).total_seconds()
        if sec >= 0:
            # Rows flushed just after the job closed still belong on the chart's last point.
            steps.append((min(sec, duration), count))
    steps.sort()
    times, totals, total = [], [], 0
    for sec, count in steps:
        total += count
        times.append(sec)
        totals.append(total)
    return times, totals


def _total_at(series: tuple[list[float], list[int]], sec: float) -> int:
    times, totals = series
    idx = bisect_right(times, sec)
    return totals[idx - 1] if idx else 0


def build_job_activity(
    *,
    t0: datetime | None,
    duration: float,
    totals: dict[str, int],
    marks: dict[str, list[tuple[Any, int]]],
) -> dict[str, Any]:
    """Cumulative requests/items/errors at evenly spaced times across the job's runtime.

    ``totals`` holds the job's counters and ``marks`` the rows behind each one.
    Each mark is ``(timestamp, rows)``: the last write in one batch of rows and
    how many rows that batch stored.
    """
    if t0 is None:
        return {"duration_seconds": 0.0, "points": [{"t": 0.0, **totals}]}
    series = {key: _running_totals(rows, t0, duration) for key, rows in marks.items()}
    # No row timestamps to go on: draw a straight line up to the job's totals.
    estimate = not any(times for times, _ in series.values())
    points = []
    for i in range(_ACTIVITY_SLICES + 1):
        sec = duration * i / _ACTIVITY_SLICES
        if estimate:
            point = {key: round(total * i / _ACTIVITY_SLICES) for key, total in totals.items()}
        else:
            at = {key: _total_at(rows, sec) for key, rows in series.items()}
            point = {key: at.get(key, 0) for key in totals}
            # Same rule as the job's errors_count: a spider-callback error is logged
            # and may also be stored on its request, so those two are not added up.
            point["errors"] = at.get("error_logs", 0) + max(
                at.get("error_requests", 0), at.get("error_callbacks", 0)
            )
        points.append({"t": sec, **point})
    return {"duration_seconds": duration, "points": points}


def _empty_dashboard():
    return dict.fromkeys(_DASH_KEYS, 0)


def _dashboard_payload(row):
    out = {}
    for i, key in enumerate(_DASH_KEYS):
        val = row[i] if i < len(row) else 0
        out[key] = int(val or 0)
    return out


def _search_page(client, index, query, page, page_size, sort):
    from opensearchpy.exceptions import NotFoundError, RequestError

    from scrapy_ingest.database.search import _ignore_cluster_warnings

    body = {
        "from": (page - 1) * page_size,
        "size": page_size,
        "sort": sort,
        "query": query,
    }

    def _run(payload):
        with _ignore_cluster_warnings():
            return client._client.search(index=index, body=payload)

    try:
        resp = _run(body)
    except NotFoundError:
        return [], 0
    except RequestError as exc:
        text = str(exc).lower()
        if "index_not_found" in text:
            return [], 0
        if sort and ("sort" in text or "no mapping" in text or "unknown field" in text):
            resp = _run({**body, "sort": ["_doc"]})
        else:
            raise
    hits = resp.get("hits", {}).get("hits", [])
    raw_total = resp.get("hits", {}).get("total", 0)
    total = raw_total["value"] if isinstance(raw_total, dict) else int(raw_total or 0)
    return [
        {**(hit.get("_source") or {}), "_id": hit.get("_id")} for hit in hits
    ], total


def _search_dashboard(client, index, query, *, spiders_index=None):
    from scrapy_ingest.database.search import _ignore_cluster_warnings

    body = {
        "size": 0,
        "query": query,
        "aggs": {
            "running": {"filter": {"term": {"status": "running"}}},
            "finished": {"filter": {"term": {"status": "finished"}}},
            "total_items": {"sum": {"field": "items_count"}},
            "total_requests": {"sum": {"field": "requests_count"}},
            "total_errors": {"sum": {"field": "errors_count"}},
            "spiders_by_id": {"cardinality": {"field": "spider_id"}},
            "spiders_by_name": {"cardinality": {"field": "spider_name.keyword"}},
        },
    }
    with _ignore_cluster_warnings():
        resp = client._client.search(index=index, body=body)
    aggs = resp.get("aggregations", {})
    raw_total = resp.get("hits", {}).get("total", 0)
    total_jobs = (
        raw_total["value"] if isinstance(raw_total, dict) else int(raw_total or 0)
    )
    spider_count = int(aggs.get("spiders_by_id", {}).get("value") or 0)
    if spider_count <= 0:
        spider_count = int(aggs.get("spiders_by_name", {}).get("value") or 0)
    if spider_count <= 0 and spiders_index:
        spider_count = _search_index_doc_count(client, spiders_index)
    return {
        "total_jobs": total_jobs,
        "running": int(aggs.get("running", {}).get("doc_count") or 0),
        "finished": int(aggs.get("finished", {}).get("doc_count") or 0),
        "total_items": int(aggs.get("total_items", {}).get("value") or 0),
        "total_requests": int(aggs.get("total_requests", {}).get("value") or 0),
        "total_errors": int(aggs.get("total_errors", {}).get("value") or 0),
        "spider_count": spider_count,
    }


def _search_index_doc_count(client, index):
    from opensearchpy.exceptions import NotFoundError

    from scrapy_ingest.database.search import _ignore_cluster_warnings

    try:
        with _ignore_cluster_warnings():
            resp = client._client.count(index=index)
        return int(resp.get("count") or 0)
    except NotFoundError:
        return 0


def _normalize_search_job_row(doc):
    if not doc:
        return doc
    out = dict(doc)
    if not out.get("job_id") and out.get("_id") is not None:
        out["job_id"] = out["_id"]
    return out


def _parse_json(raw: Any) -> Any:
    if raw is None:
        return None
    if isinstance(raw, (dict, list)):
        return raw
    if isinstance(raw, (bytes, bytearray)):
        raw = raw.decode()
    if isinstance(raw, str):
        text = raw.strip()
        if not text:
            return None
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return raw
    return raw


class _LockedDB:
    """Serialize access to one DB connection from FastAPI worker threads."""

    __slots__ = ("_db", "_lock")

    _SQL = frozenset({"execute", "fetchall", "executemany", "commit", "rollback", "close"})

    def __init__(self, db, lock: threading.Lock):
        self._db = db
        self._lock = lock

    def __getattr__(self, name: str):
        attr = getattr(self._db, name)
        if name not in self._SQL:
            return attr

        def call(*args, **kwargs):
            with self._lock:
                return attr(*args, **kwargs)

        return call


class IngestReader:
    """Paginated reads against the configured ingest destination."""

    def __init__(self, settings):
        self.settings = settings
        self._db = None
        self._search = None
        if settings.ingest_to_database:
            from scrapy_ingest.database.connection import DatabaseConnection

            lock = threading.Lock()
            self._db = _LockedDB(
                DatabaseConnection.open(settings.db_url), lock
            )
        elif settings.ingest_to_search:
            from scrapy_ingest.database.search import SearchClient

            self._search = SearchClient(settings)
        else:
            raise RuntimeError("No ingest destination configured")

    def close(self) -> None:
        if self._db is not None:
            self._db.close()
            self._db = None
        if self._search is not None:
            self._search.close()
            self._search = None

    @property
    def uses_sql(self) -> bool:
        return self._db is not None

    def jobs_dashboard(self, *, status=None, spider=None):
        if self._db is not None:
            where, params = _dashboard_sql_list_filters(self.settings, status, spider)
            row = _fetchall(
                self._db,
                f"""
                SELECT
                    COUNT(*),
                    SUM(CASE WHEN LOWER(COALESCE(j.status, '')) = 'running' THEN 1 ELSE 0 END),
                    SUM(CASE WHEN LOWER(COALESCE(j.status, '')) = 'finished' THEN 1 ELSE 0 END),
                    COALESCE(SUM(j.items_count), 0),
                    COALESCE(SUM(j.requests_count), 0),
                    COALESCE(SUM(j.errors_count), 0),
                    COUNT(DISTINCT j.spider_id)
                FROM {jobs_from_clause(self.settings)}{where}
                """,
                params,
            )
            return _dashboard_payload(row[0]) if row else _empty_dashboard()
        return _search_dashboard(
            self._search,
            self.settings.db_jobs_table,
            _search_query(self._search, self.settings, status, spider),
            spiders_index=self.settings.db_spiders_table,
        )

    def list_jobs(self, *, page=1, page_size=25, status=None, spider=None):
        page, page_size = _clamp_page(page, page_size, max_size=200)
        offset = (page - 1) * page_size
        if self._db is not None:
            where, params = _dashboard_sql_list_filters(self.settings, status, spider)
            total = int(
                (
                    _fetchall(
                        self._db,
                        f"SELECT COUNT(*) FROM {jobs_from_clause(self.settings)}{where}",
                        params,
                    )
                    or [(0,)]
                )[0][0]
            )
            order = _job_order_sql(self.settings).replace("started_at", "j.started_at").replace(
                "id DESC", "j.id DESC"
            )
            rows = _fetchall(
                self._db,
                f"{jobs_select_sql(self.settings, _KEYS)}{where} "
                f"ORDER BY {order} LIMIT %s OFFSET %s",
                params + (page_size, offset),
            )
            items = [
                {k: serialize_value(r[i]) for i, k in enumerate(_KEYS)} for r in rows
            ]
            return _page_payload(items, page, page_size, total)
        query = _search_query(self._search, self.settings, status, spider)
        rows, total = _search_page(
            self._search,
            self.settings.db_jobs_table,
            query,
            page,
            page_size,
            sort=[{"started_at": {"order": "desc", "unmapped_type": "date"}}],
        )
        return _page_payload(
            _search_jobs_payload(self._search, self.settings, rows), page, page_size, total
        )

    def live_payload(self, sub: dict[str, Any]) -> dict[str, Any] | None:
        """Payload for ``/ws/live`` (same data as REST list/detail endpoints)."""
        channel = sub.get("channel")
        status = sub.get("status") or None
        spider = sub.get("spider") or None
        if channel == "home":
            page, page_size = _clamp_page(
                int(sub.get("page") or 1),
                int(sub.get("page_size") or 25),
                max_size=200,
            )
            return {
                "channel": "home",
                "jobs": self.list_jobs(
                    page=page, page_size=page_size, status=status, spider=spider
                ),
                "dashboard": self.jobs_dashboard(status=status, spider=spider),
            }
        if channel == "job" and sub.get("job_id"):
            return {"channel": "job", "job": self.get_job(str(sub["job_id"]))}
        return None

    def get_job(self, job_id: str):
        stats_raw = None
        spider_args_raw = None
        crawl_settings_raw = None
        if self._db is not None:
            job = fetch_job(self._db, self.settings, job_id)
            if not job:
                return None
            jobs = self.settings.db_jobs_table
            meta = self.settings.db_job_meta_table
            row = self._db.execute(
                f"""
                SELECT m.spider_args, m.crawl_settings, m.stats
                FROM {jobs} j
                LEFT JOIN {meta} m ON m.job_id = j.id
                WHERE j.job_id = %s
                """,
                (job_id,),
            )
            if row:
                spider_args_raw, crawl_settings_raw, stats_raw = row
        else:
            doc = self._search.get_document(self.settings.db_jobs_table, job_id)
            if not doc:
                return None
            spider_id = doc.get("spider_id")
            names = self._search.spider_names_by_id(
                self.settings.db_spiders_table, {spider_id}
            )
            job = {k: doc.get(k) for k in _KEYS if k != "spider_name"}
            job["spider_name"] = names.get(int(spider_id or 0), "")
            meta = self._search_meta_doc(doc.get("id"))
            stats_raw = meta.get("stats") if meta else None
            spider_args_raw = meta.get("spider_args") if meta else None
            crawl_settings_raw = meta.get("crawl_settings") if meta else None
        payload = {k: serialize_value(job.get(k)) for k in _KEYS}
        stats = _parse_job_stats(stats_raw)
        payload["stats"] = stats
        payload["stats_count"] = len(stats) if stats else 0
        spider_args = _parse_spider_args(spider_args_raw)
        payload["spider_args"] = spider_args
        su = (spider_args or {}).get("start_urls")
        payload["start_urls"] = (
            su
            if isinstance(su, list)
            else ([spider_args["url"]] if spider_args and spider_args.get("url") else None)
        )
        payload["crawl_settings"] = _parse_json_obj(crawl_settings_raw)
        return payload

    def job_activity(self, job_id: str) -> dict[str, Any] | None:
        """Chart series for one job; kept out of ``get_job`` because it reads every row."""
        job = self.get_job(job_id)
        if not job:
            return None
        t0, duration = _activity_window(job)
        totals = {key: int(job.get(f"{key}_count") or 0) for key in ("requests", "items", "errors")}
        marks: dict[str, list[tuple[Any, int]]] = {}
        if t0 is not None:
            marks = self._activity_marks(job_id, duration / _ACTIVITY_SLICES)
        return build_job_activity(t0=t0, duration=duration, totals=totals, marks=marks)

    def _activity_marks(self, job_id: str, width: float) -> dict[str, list[tuple[Any, int]]]:
        """Row batches behind the chart: all requests and items, plus the three kinds
        of error row (failed requests, standalone error logs, spider-callback logs)."""
        s = self.settings
        pk = self._internal_pk(job_id)
        if self._db is None:
            query = _job_id_query(job_id, pk)
            bad_requests, bad_logs, bad_callbacks = _search_error_filters(query)

            def marks(index, q, field="created_at"):
                return _search_activity_marks(self._search, index, q, width, field)

            return {
                "requests": marks(s.db_requests_table, query),
                "items": marks(s.db_items_table, query),
                "error_requests": marks(s.db_requests_table, bad_requests),
                "error_logs": marks(s.db_logs_table, bad_logs, "time"),
                "error_callbacks": marks(s.db_logs_table, bad_callbacks, "time"),
            }
        if pk is None:
            return {}
        sqlite = getattr(s, "db_dialect", "") == "sqlite"
        log_time = _logs_time_column(s)

        def marks(table, extra="", time_col="created_at"):
            return self._sql_activity_marks(table, pk, extra, time_col)

        return {
            "requests": marks(s.db_requests_table),
            "items": marks(s.db_items_table),
            "error_requests": marks(s.db_requests_table, sql_error_requests_clause(sqlite=sqlite)),
            "error_logs": marks(s.db_logs_table, sql_standalone_log_errors_clause(), log_time),
            "error_callbacks": marks(
                s.db_logs_table, sql_scraper_spider_error_logs_clause(sqlite=sqlite), log_time
            ),
        }

    def _sql_activity_marks(
        self, table: str, pk: int, extra: str = "", time_col: str = "created_at"
    ) -> list[tuple[Any, int]]:
        """``(time of last row, rows)`` for each of about ``_ACTIVITY_SLICES`` row batches."""
        # Rows are stored in id order, so they are counted in id ranges (from the
        # job_id index alone when unfiltered) and only the last row of each range
        # is read for its timestamp.
        where = f"FROM {table} WHERE job_id = %s"
        lo, hi = _fetchall(self._db, f"SELECT MIN(id), MAX(id) {where}", (pk,))[0]
        if lo is None:
            return []
        step = (int(hi) - int(lo)) // _ACTIVITY_SLICES + 1
        div = "DIV" if getattr(self.settings, "db_dialect", "") == "mysql" else "/"
        batches = _fetchall(
            self._db,
            f"SELECT MAX(id), COUNT(*) {where} {extra} GROUP BY (id - {int(lo)}) {div} {step}",
            (pk,),
        )
        rows = {int(last): int(count) for last, count in batches}
        if not rows:
            return []
        stamps = _fetchall(
            self._db,
            f"SELECT id, {time_col} FROM {table} WHERE id IN ({','.join(map(str, rows))})",
        )
        return [(stamp, rows[int(i)]) for i, stamp in stamps if stamp is not None]

    def list_items(self, job_id: str, *, page=1, page_size=50, q=None):
        page, page_size = _clamp_page(page, page_size, max_size=200)
        return self._list_items(job_id, page, page_size, q)

    def list_requests(
        self, job_id: str, *, page=1, page_size=50, success=None, request_id=None
    ):
        page, page_size = _clamp_page(page, page_size, max_size=200)
        return self._list_requests(job_id, page, page_size, success, request_id)

    def list_logs(self, job_id: str, *, page=1, page_size=25, level=None, q=None):
        page, page_size = _clamp_page(page, page_size, max_size=500)
        return self._list_logs(job_id, page, page_size, level, q)

    def _internal_pk(self, external_job_id: str) -> int | None:
        if self._db is not None:
            return _internal_job_pk(self._db, self.settings, external_job_id)
        return search_job_pk(self._search, self.settings, external_job_id)

    def _search_meta_doc(self, job_pk):
        if job_pk is None:
            return None
        rows, _ = _search_page(
            self._search,
            self.settings.db_job_meta_table,
            {"term": {"job_id": int(job_pk)}},
            1,
            1,
            sort=[{"id": {"order": "desc", "unmapped_type": "long"}}],
        )
        return rows[0] if rows else None

    def _list_items(self, external_job_id, page, page_size, q):
        if self._db is not None:
            pk = self._internal_pk(external_job_id)
            if pk is None:
                return _page_payload([], page, page_size, 0)
            table = self.settings.db_items_table
            search_sql, search_params = _sql_item_search_fragment(self.settings, q)
            total = int(
                (
                    _fetchall(
                        self._db,
                        f"SELECT COUNT(*) FROM {table} WHERE job_id = %s{search_sql}",
                        (pk, *search_params),
                    )
                    or [(0,)]
                )[0][0]
            )
            rows = _fetchall(
                self._db,
                f"SELECT id, item, created_at FROM {table} WHERE job_id = %s{search_sql} "
                f"ORDER BY id LIMIT %s OFFSET %s",
                (pk, *search_params, page_size, (page - 1) * page_size),
            )
            items = [
                {
                    "id": r[0],
                    "created_at": serialize_value(r[2]),
                    "item": _parse_json(r[1]),
                }
                for r in rows
            ]
            return _page_payload(items, page, page_size, total)
        pk = self._internal_pk(external_job_id)
        query = _merge_search_query(
            _job_id_query(external_job_id, pk), _search_item_text_filter(q)
        )
        rows, total = _search_page(
            self._search,
            self.settings.db_items_table,
            query,
            page,
            page_size,
            sort=[
                {"created_at": {"order": "asc", "unmapped_type": "date"}},
                {"id": {"order": "asc", "unmapped_type": "long"}},
            ],
        )
        items = [
            {
                "id": d.get("id", d.get("_id")),
                "created_at": serialize_value(d.get("created_at")),
                "item": _parse_json(d.get("item")),
            }
            for d in rows
        ]
        return _page_payload(items, page, page_size, total)

    def _list_requests(self, external_job_id, page, page_size, success, request_id):
        if self._db is not None:
            pk = self._internal_pk(external_job_id)
            if pk is None:
                return _page_payload([], page, page_size, 0)
            table = self.settings.db_requests_table
            extra, params = self._request_filters(success, pk, request_id)
            total = int(
                (
                    _fetchall(
                        self._db,
                        f"SELECT COUNT(*) FROM {table} WHERE job_id = %s{extra}",
                        tuple(params),
                    )
                    or [(0,)]
                )[0][0]
            )
            rows = _fetchall(
                self._db,
                f"SELECT id, url, method, status_code, response_time_secs, "
                f"response_size_bytes, success, error, parent_url, parent_id, "
                f"fingerprint, created_at "
                f"FROM {table} WHERE job_id = %s{extra} ORDER BY id LIMIT %s OFFSET %s",
                tuple(params) + (page_size, (page - 1) * page_size),
            )
            items = [self._request_row(r) for r in rows]
            return _page_payload(items, page, page_size, total)
        pk = self._internal_pk(external_job_id)
        query = _job_id_query(external_job_id, pk)
        if success is not None:
            query = {"bool": {"must": [query, {"term": {"success": success}}]}}
        if request_id is not None:
            query = {"bool": {"must": [query, {"term": {"id": request_id}}]}}
        rows, total = _search_page(
            self._search,
            self.settings.db_requests_table,
            query,
            page,
            page_size,
            sort=[
                {"created_at": {"order": "asc", "unmapped_type": "date"}},
                {"id": {"order": "asc", "unmapped_type": "long"}},
            ],
        )
        return _page_payload(
            [self._request_doc(d) for d in rows], page, page_size, total
        )

    def _list_logs(self, external_job_id, page, page_size, level, q):
        if self._db is not None:
            pk = self._internal_pk(external_job_id)
            if pk is None:
                return _page_payload([], page, page_size, 0)
            table = self.settings.db_logs_table
            time_col = _logs_time_column(self.settings)
            params: list[Any] = [pk]
            extra = ""
            if level:
                extra += " AND level = %s"
                params.append(level)
            search_sql, search_params = _sql_log_search_fragment(self.settings, q)
            extra += search_sql
            params.extend(search_params)
            total = int(
                (
                    _fetchall(
                        self._db,
                        f"SELECT COUNT(*) FROM {table} WHERE job_id = %s{extra}",
                        tuple(params),
                    )
                    or [(0,)]
                )[0][0]
            )
            rows = _fetchall(
                self._db,
                f"SELECT id, {time_col}, level, logger, message, exception "
                f"FROM {table} WHERE job_id = %s{extra} ORDER BY id LIMIT %s OFFSET %s",
                tuple(params) + (page_size, (page - 1) * page_size),
            )
            return _page_payload(
                [self._log_row(r) for r in rows], page, page_size, total
            )
        pk = self._internal_pk(external_job_id)
        query = _job_id_query(external_job_id, pk)
        if level:
            query = {"bool": {"must": [query, {"term": {"level": level}}]}}
        query = _merge_search_query(
            query, _search_text_filter(q, ("message", "exception", "logger"))
        )
        rows, total = _search_page(
            self._search,
            self.settings.db_logs_table,
            query,
            page,
            page_size,
            sort=[
                {"time": {"order": "asc", "unmapped_type": "date"}},
                {"id": {"order": "asc", "unmapped_type": "long"}},
            ],
        )
        return _page_payload([self._log_doc(d) for d in rows], page, page_size, total)

    def _success_clause(self, success, pk):
        params: list[Any] = [pk]
        if success is None:
            return "", params
        sqlite = getattr(self.settings, "db_dialect", "postgres") == "sqlite"
        if success is True:
            return (
                " AND success = %s" if sqlite else " AND success IS TRUE",
                params + ([1] if sqlite else []),
            )
        return (
            " AND success = %s" if sqlite else " AND success IS FALSE",
            params + ([0] if sqlite else []),
        )

    def _request_filters(self, success, pk, request_id):
        extra, params = self._success_clause(success, pk)
        if request_id is not None:
            extra += " AND id = %s"
            params = [*params, request_id]
        return extra, params

    @staticmethod
    def _request_row(row):
        return {
            "id": row[0],
            "url": row[1],
            "method": row[2],
            "status_code": row[3],
            "response_time_secs": row[4],
            "response_size_bytes": row[5],
            "success": row[6],
            "error": row[7],
            "parent_url": row[8],
            "parent_id": row[9],
            "fingerprint": row[10],
            "created_at": serialize_value(row[11]),
        }

    @staticmethod
    def _request_doc(doc):
        return {
            "id": doc.get("id", doc.get("_id")),
            "url": doc.get("url"),
            "method": doc.get("method"),
            "status_code": doc.get("status_code"),
            "response_time_secs": doc.get("response_time_secs"),
            "response_size_bytes": doc.get("response_size_bytes"),
            "success": doc.get("success"),
            "error": doc.get("error"),
            "parent_url": doc.get("parent_url"),
            "parent_id": doc.get("parent_id"),
            "fingerprint": doc.get("fingerprint"),
            "created_at": serialize_value(doc.get("created_at")),
        }

    @staticmethod
    def _log_row(row):
        return {
            "id": row[0],
            "time": serialize_value(row[1]),
            "level": row[2],
            "logger": row[3],
            "message": row[4],
            "exception": row[5],
        }

    @staticmethod
    def _log_doc(doc):
        return {
            "id": doc.get("id", doc.get("_id")),
            "time": serialize_value(doc.get("time")),
            "level": doc.get("level"),
            "logger": doc.get("logger"),
            "message": doc.get("message"),
            "exception": doc.get("exception"),
        }
