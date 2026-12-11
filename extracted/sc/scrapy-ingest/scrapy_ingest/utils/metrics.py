"""Job metric helpers shared by SQL and search writers."""

ERROR_LEVELS = frozenset({"ERROR", "CRITICAL"})

# Scrapy loggers that repeat failures already stored on job_requests.
DUPLICATE_ERROR_LOGGERS = frozenset({"scrapy.core.scraper"})
SCRAPER_SPIDER_ERROR_MARKER = "Spider error processing"


def count_standalone_log_errors(log_entries):
    """Count ERROR/CRITICAL logs that are not request-level duplicates."""
    return sum(
        1
        for entry in log_entries
        if entry.get("level") in ERROR_LEVELS
        and entry.get("logger") not in DUPLICATE_ERROR_LOGGERS
    )


def count_scraper_spider_error_logs(log_entries):
    """Spider-callback ERROR lines from ``scrapy.core.scraper``."""
    return sum(
        1
        for entry in log_entries
        if entry.get("level") in ERROR_LEVELS
        and entry.get("logger") in DUPLICATE_ERROR_LOGGERS
        and SCRAPER_SPIDER_ERROR_MARKER in str(entry.get("message") or "")
    )


def request_counts_as_error(req) -> bool:
    """True when a failed request should increment ``errors_count`` (not plain 4xx
    HTTP)."""
    if req.get("success") is not False:
        return False
    status = req.get("status_code")
    if status is None:
        return True
    try:
        code = int(status)
    except (TypeError, ValueError):
        return True
    return not (400 <= code < 500)


def compute_errors_count(
    error_requests,
    standalone_log_errors,
    scraper_spider_error_logs=0,
):
    """Job ``errors_count``: exceptional request failures, standalone logs, and
    spider-callback ERROR logs only when not already reflected on request rows.
    """
    requests = int(error_requests or 0)
    base = requests + int(standalone_log_errors or 0)
    scraper = int(scraper_spider_error_logs or 0)
    if scraper <= requests:
        return base
    return base + (scraper - requests)


def sql_error_requests_clause(*, sqlite: bool = False) -> str:
    """SQL filter for failed requests that count toward ``errors_count``."""
    failed = "success = 0" if sqlite else "success IS FALSE"
    return (
        f"AND {failed} "
        "AND (status_code IS NULL OR status_code < 400 OR status_code >= 500)"
    )


def sql_standalone_log_errors_clause():
    """SQL fragment excluding duplicate request error loggers."""
    names = ", ".join(f"'{name}'" for name in sorted(DUPLICATE_ERROR_LOGGERS))
    return (
        "AND level IN ('ERROR', 'CRITICAL') "
        f"AND (logger IS NULL OR logger NOT IN ({names}))"
    )


def sql_scraper_spider_error_logs_clause(*, sqlite: bool = False) -> str:
    """SQL filter for scraper spider-callback ERROR logs."""
    # psycopg2/PyMySQL treat ``%`` in query strings as placeholders — escape for LIKE.
    wild = "%" if sqlite else "%%"
    pattern = f"{wild}{SCRAPER_SPIDER_ERROR_MARKER}{wild}"
    return (
        "AND level IN ('ERROR', 'CRITICAL') "
        "AND logger = 'scrapy.core.scraper' "
        f"AND message LIKE '{pattern}'"
    )
