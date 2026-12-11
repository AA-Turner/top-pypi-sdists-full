"""Command-line helpers for scrapy-ingest."""

from __future__ import annotations

import argparse
import sys
import threading
import time
from typing import Callable, TypeVar, cast

T = TypeVar("T")

from .config.settings import Settings, validate_settings
from .exceptions import ConfigurationError, IngestConnectionError
from .export.items import export_items_to_csv
from .jobs.show import load_job_report, load_jobs_list
from .utils.console import format_table, info
from .utils.summary import display_database

_SPINNER, _MIN_SPIN, _WIDTH = "|/-\\", 0.5, 88


def _progress(text, *, done=False):
    suffix = "\n" if done else ""
    sys.stdout.write(f"\r{text.ljust(_WIDTH)}{suffix}")
    sys.stdout.flush()


def _truncate(text, limit=72):
    text = " ".join(str(text).split())
    return text if len(text) <= limit else f"{text[: limit - 3]}..."


def _run_spinner(message: str, action: Callable[[], T]) -> T:
    box: dict[str, object] = {}

    def worker():
        try:
            box["v"] = action()
        except Exception as exc:
            box["e"] = exc

    t = threading.Thread(target=worker, daemon=True)
    t.start()
    t0, i = time.monotonic(), 0
    while True:
        _progress(f"  {_SPINNER[i % 4]} {message}")
        if not t.is_alive() and time.monotonic() - t0 >= _MIN_SPIN:
            break
        time.sleep(0.12)
        i += 1
    t.join(120)
    if "e" in box:
        raise box["e"]  # type: ignore[misc]
    if "v" not in box:
        raise RuntimeError(f"Spinner action did not complete: {message}")
    return cast(T, box["v"])


def _steps(use_spinner: bool):
    def run(msg: str, fn: Callable[[], T]) -> T:
        return _run_spinner(msg, fn) if use_spinner else fn()

    def finish(msg, status):
        if use_spinner:
            _progress(f"  [{status}] {msg}", done=True)

    return run, finish


def _load_crawler_settings(db_url=None, search_url=None):
    try:
        from scrapy.utils.project import get_project_settings

        crawler_settings = get_project_settings()
    except Exception:
        from scrapy.settings import Settings as ScrapySettings

        crawler_settings = ScrapySettings()
    for key, value in (("DB_URL", db_url), ("SEARCH_URL", search_url)):
        if value is not None:
            crawler_settings.set(key, value, priority="cmdline")
    return crawler_settings


def _ping_db(settings):
    from .database.connection import DatabaseConnection

    db = DatabaseConnection(settings.db_url)
    db.close()


def _ping_search(settings):
    from .database.search import SearchClient

    client = SearchClient(settings)
    client.ping()
    client.close()


def _verify_search_indexes(settings):
    from .database.search import SearchClient
    from .database.search_verify import verify_search_indexes

    client = SearchClient(settings)
    try:
        return verify_search_indexes(client, settings)
    finally:
        client.close()


def run_check_config(db_url=None, search_url=None, use_spinner=True):
    """Validate settings and ping configured database and search destinations."""
    rows, ok = [], True
    run, finish = _steps(use_spinner)

    try:
        settings = run(
            "Loading Scrapy settings",
            lambda: Settings(_load_crawler_settings(db_url, search_url)),
        )
        finish("Loading Scrapy settings", "OK")
    except Exception:
        finish("Loading Scrapy settings", "FAIL")
        raise

    try:
        run("Validating configuration", lambda: validate_settings(settings) or True)
        rows.append(
            ("config", "destinations", "OK", "at least one destination configured")
        )
        finish("Validating configuration", "OK")
    except ConfigurationError as exc:
        rows.append(("config", "destinations", "FAIL", _truncate(exc)))
        finish("Validating configuration", "FAIL")
        return False, rows

    for kind, enabled, url, skip, ping, ok_msg, info_row in (
        (
            "database",
            settings.ingest_to_database,
            settings.db_url,
            "Database ping",
            lambda: _ping_db(settings),
            "connected",
            ("tables", settings.db_jobs_table),
        ),
        (
            "search",
            settings.ingest_to_search,
            settings.search_url,
            "Search ping",
            lambda: _ping_search(settings),
            "cluster responded",
            ("indexes", settings.db_jobs_table),
        ),
    ):
        if not enabled:
            rows.append(("config", kind, "-", "not configured"))
            finish(skip, "SKIP")
            continue
        target = display_database(url)
        rows.append(("config", kind, "OK", target))
        label = f"Pinging {kind} ({target})"
        try:
            run(label, ping)
            rows.append(("ping", kind, "OK", ok_msg))
            finish(label, "OK")
            if kind == "search":
                verify_label = "Verifying search index layout"
                try:
                    index_rows = run(
                        verify_label, lambda: _verify_search_indexes(settings)
                    )
                    rows.extend(index_rows)
                    finish(verify_label, "OK")
                except IngestConnectionError as exc:
                    ok = False
                    rows.append(("indexes", "search", "FAIL", _truncate(exc)))
                    finish(verify_label, "FAIL")
        except IngestConnectionError as exc:
            ok = False
            rows.append(("ping", kind, "FAIL", _truncate(exc)))
            finish(label, "FAIL")
        rows.append((info_row[0], kind, "info", info_row[1]))

    return ok, rows


def run_jobs_show(
    job_id=None,
    db_url=None,
    search_url=None,
    limit=50,
    status=None,
    spider=None,
    use_spinner=True,
):
    """Load job(s) from SQL or search; return ``(job, report, error)``."""
    run, finish = _steps(use_spinner)
    try:
        settings = run(
            "Loading Scrapy settings",
            lambda: Settings(_load_crawler_settings(db_url, search_url)),
        )
        validate_settings(settings)
        finish("Loading Scrapy settings", "OK")
    except ConfigurationError as exc:
        finish("Loading Scrapy settings", "FAIL")
        return None, None, str(exc)

    if job_id:
        label = f"Loading job ({job_id})"
        loader = lambda: load_job_report(settings, job_id)
    else:
        label = "Loading jobs"
        loader = lambda: (
            None,
            load_jobs_list(settings, limit=limit, status=status, spider=spider),
        )

    try:
        job, report = run(label, loader)
    except IngestConnectionError as exc:
        finish(label, "FAIL")
        return None, None, f"connection error: {_truncate(exc)}"

    if job_id and not job:
        finish(label, "FAIL")
        return None, None, f"job not found: {job_id}"
    finish(label, "OK")
    return job, report, None


def run_export_items(
    output_path,
    *,
    job_id=None,
    spider=None,
    fields=None,
    utf8_sig=False,
    use_spinner=True,
):
    """Export items to CSV; return ``(count, error)``."""
    run, finish = _steps(use_spinner)
    try:
        settings = run(
            "Loading Scrapy settings",
            lambda: Settings(_load_crawler_settings()),
        )
        validate_settings(settings)
        finish("Loading Scrapy settings", "OK")
    except ConfigurationError as exc:
        finish("Loading Scrapy settings", "FAIL")
        return 0, str(exc)

    label = "Exporting items"
    try:
        count, _columns = run(
            label,
            lambda: export_items_to_csv(
                settings,
                output_path,
                job_id=job_id,
                spider=spider,
                fields=fields,
                utf8_sig=utf8_sig,
            ),
        )
    except ConfigurationError as exc:
        finish(label, "FAIL")
        return 0, str(exc)
    except IngestConnectionError as exc:
        finish(label, "FAIL")
        return 0, f"connection error: {_truncate(exc)}"

    finish(label, "OK")
    return count, None


def export_items_command(args):
    fields = None
    if args.fields:
        fields = [part.strip() for part in args.fields.split(",") if part.strip()]
    count, error = run_export_items(
        args.output,
        job_id=args.job_id,
        spider=args.spider,
        fields=fields,
        utf8_sig=args.utf8_sig,
    )
    if error:
        info(f"scrapy-ingest export items: {error}")
        return 1
    info(f"scrapy-ingest export items: wrote {count} row(s) to {args.output}")
    return 0


def jobs_show_command(args):
    _, report, error = run_jobs_show(
        args.job_id,
        db_url=args.db_url,
        search_url=args.search_url,
        limit=args.limit,
        status=args.status,
        spider=args.spider,
    )
    if error:
        info(f"scrapy-ingest jobs show: {error}")
        return 1
    info(f"\n{report}\n")
    return 0


def check_config_command(args):
    ok, rows = run_check_config(db_url=args.db_url, search_url=args.search_url)
    info("")
    info(format_table(("Step", "Destination", "Status", "Detail"), rows))
    info("")
    info(
        "scrapy-ingest check-config: "
        + (
            "all configured destinations are reachable."
            if ok
            else "one or more checks failed."
        )
    )
    return 0 if ok else 1


def main(argv=None):
    parser = argparse.ArgumentParser(prog="scrapy-ingest")
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser(
        "check-config", help="Validate DB_URL / SEARCH_URL and ping destinations"
    )
    check.add_argument("--db-url", help="Override DB_URL from Scrapy settings")
    check.add_argument("--search-url", help="Override SEARCH_URL from Scrapy settings")
    check.set_defaults(func=check_config_command)

    jobs = sub.add_parser("jobs", help="Query persisted ingest jobs")
    jobs_sub = jobs.add_subparsers(dest="jobs_command", required=True)
    show = jobs_sub.add_parser("show", help="Show job summary or list recent jobs")
    show.add_argument(
        "job_id",
        nargs="?",
        help="Job id (omit to list recent jobs)",
    )
    show.add_argument("--db-url", help="Override DB_URL from Scrapy settings")
    show.add_argument("--search-url", help="Override SEARCH_URL from Scrapy settings")
    show.add_argument(
        "--limit",
        type=int,
        default=50,
        help="Max jobs to list when job_id is omitted (default: 50)",
    )
    show.add_argument(
        "--status",
        help="Filter listed jobs by status (list mode only, e.g. running, finished)",
    )
    show.add_argument(
        "--spider",
        help="Filter listed jobs by spider name (list mode only)",
    )
    show.set_defaults(func=jobs_show_command)

    export = sub.add_parser("export", help="Export ingest data to flat files")
    export_sub = export.add_subparsers(dest="export_command", required=True)
    export_items = export_sub.add_parser("items", help="Export scraped items to CSV")
    export_items.add_argument(
        "-o",
        "--output",
        required=True,
        help="Output CSV path",
    )
    export_items.add_argument(
        "--job-id",
        help="External job id (same as jobs show)",
    )
    export_items.add_argument(
        "--spider",
        help="Export all items from every job for this spider (omit --job-id)",
    )
    export_items.add_argument(
        "--fields",
        help="Comma-separated column list (default: union of all item keys)",
    )
    export_items.add_argument(
        "--utf8-sig",
        action="store_true",
        help="Write UTF-8 with BOM for Excel",
    )
    export_items.set_defaults(func=export_items_command)

    dashboard = sub.add_parser(
        "dashboard", help="Start the read-only web dashboard (FastAPI)"
    )
    dashboard.add_argument(
        "--host", default="127.0.0.1", help="Bind address (default: 127.0.0.1)"
    )
    dashboard.add_argument(
        "--port", type=int, default=8765, help="HTTP port (default: 8765)"
    )
    dashboard.add_argument("--db-url", help="Override DB_URL from Scrapy settings")
    dashboard.add_argument(
        "--search-url", help="Override SEARCH_URL from Scrapy settings"
    )
    dashboard.add_argument(
        "--reload", action="store_true", help="Auto-reload (development)"
    )
    dashboard.add_argument(
        "--no-browser",
        action="store_true",
        help="Do not open the dashboard in a browser",
    )
    dashboard.set_defaults(func=dashboard_command)

    args = parser.parse_args(argv)
    return args.func(args)


def dashboard_command(args):
    try:
        from ingest_dashboard.cli import run_server
    except ImportError:
        info(
            'scrapy-ingest dashboard: install optional deps with pip install "scrapy-ingest[dashboard]"'
        )
        return 1
    try:
        run_server(
            host=args.host,
            port=args.port,
            db_url=args.db_url,
            search_url=args.search_url,
            reload=args.reload,
            open_browser=not args.no_browser,
        )
    except ImportError:
        info(
            'scrapy-ingest dashboard: install optional deps with pip install "scrapy-ingest[dashboard]"'
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
