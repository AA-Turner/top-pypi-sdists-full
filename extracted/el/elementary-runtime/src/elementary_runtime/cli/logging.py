import logging
import sys

from elementary_runtime.cli.errors import CliError

LOG_LEVELS = ("CRITICAL", "ERROR", "WARNING", "INFO", "DEBUG")

# httpx logs one line per request at INFO, which is a line per heartbeat.
_QUIET_LOGGERS = ("httpx", "httpcore")

# Formatter.format adds these while rendering. They are not caller extras.
_STANDARD_LOG_RECORD_KEYS = frozenset(logging.makeLogRecord({}).__dict__) | {
    "asctime",
    "message",
}


class _ExtraFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        rendered = super().format(record)
        extras = [
            f"{key}={value}"
            for key, value in record.__dict__.items()
            if key not in _STANDARD_LOG_RECORD_KEYS
        ]
        if not extras:
            return rendered
        return f"{rendered} {' '.join(extras)}"


def parse_log_level(value: str) -> str:
    normalized = value.upper()
    if normalized not in LOG_LEVELS:
        raise CliError(f"log level must be one of: {', '.join(LOG_LEVELS)}")
    return normalized


def configure_logging(level: str) -> None:
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(
        _ExtraFormatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
    )
    logging.basicConfig(level=level, handlers=[handler], force=True)
    for name in _QUIET_LOGGERS:
        logging.getLogger(name).setLevel(logging.WARNING)
