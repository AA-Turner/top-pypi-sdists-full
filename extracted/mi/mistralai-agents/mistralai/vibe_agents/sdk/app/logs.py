"""A deployed agent's runtime logs, for `agents logs`.

The Workflows API serves a managed worker's stdout and stderr by its deployment's name. A user knows the
agent's name, so the name is resolved to the agent, and the agent to its deployment, first. A served
agent has no managed deployment: its logs are in the terminal that runs `agents serve`.
"""

from __future__ import annotations

import asyncio
import json
import re
from collections.abc import AsyncIterator
from datetime import datetime, timedelta
from enum import IntEnum

import httpx
from pydantic import BaseModel, ConfigDict, Field, JsonValue, ValidationError, field_serializer

from mistralai.vibe_agents._http import _InternalHTTPClient
from mistralai.vibe_agents.agents_client import AgentsClient

from . import config, runtime_logs
from .runtime_logs import LogEntry, LogOrder, LogsPage, terminal_safe

# The most lines `agents logs` prints first; they are read a page at a time.
MAX_LINES = 1000
_FOLLOW_INTERVAL_SECONDS = 2.0


class LogsError(Exception):
    pass


class LogRetentionError(LogsError):
    """The agent's logs start before the organization's log retention window, so the platform refuses to read them.

    A read starts at the deployment's creation by default, and the platform refuses the whole read when
    that is older than the retention window, instead of returning the lines it still keeps.
    """


class Level(IntEnum):
    DEBUG = 10
    INFO = 20
    WARNING = 30
    ERROR = 40
    CRITICAL = 50


class LogLine(BaseModel):
    """One log line, with what could be read from its own format.

    A worker logs in several formats at once: the Workflows SDK as JSON, structlog to a console, the
    Temporal core as Rust `tracing` lines, and Python itself as plain warnings and tracebacks. A line
    whose format is not recognised keeps its whole text as ``message`` and has no level.
    """

    model_config = ConfigDict(frozen=True)

    created_at: datetime | None = Field(serialization_alias="time")
    stream: str | None
    text: str
    level: Level | None = None
    logger: str | None = None
    message: str = ""
    fields: dict[str, JsonValue] = {}
    detail: str | None = None

    @property
    def is_platform(self) -> bool:
        """A line the platform logged about the instance, not one the worker printed."""
        return self.stream == "koyeb"

    @field_serializer("created_at", when_used="json")
    def _serialize_created_at(self, created_at: datetime | None) -> str | None:
        return created_at.isoformat() if created_at else None

    @field_serializer("level", when_used="json")
    def _serialize_level(self, level: Level | None) -> str | None:
        return level.name.lower() if level else None

    def to_record(self) -> dict[str, JsonValue]:
        """The line as ``agents logs --json`` prints it, without the raw ``text``."""
        return self.model_dump(mode="json", by_alias=True, exclude={"text"})

    @property
    def is_continuation(self) -> bool:
        """An indented line, such as a traceback frame: it belongs to the line before it."""
        return self.level is None and self.text[:1].isspace()


def parse_level(name: str) -> Level | None:
    return _LEVEL_NAMES.get(name.strip().lower())


_LEVEL_NAMES = {
    "trace": Level.DEBUG,
    "debug": Level.DEBUG,
    "info": Level.INFO,
    "warn": Level.WARNING,
    "warning": Level.WARNING,
    "error": Level.ERROR,
    "exception": Level.ERROR,
    "critical": Level.CRITICAL,
    "fatal": Level.CRITICAL,
}
# Rust `tracing`, as the Temporal core prints it: `2026-10-21T12:00:24.513600Z ERROR target::path: message`.
_TRACING_LINE = re.compile(
    r"^\d{4}-\d\d-\d\dT[\d:.]+Z?\s+(?P<level>TRACE|DEBUG|INFO|WARN|ERROR)\s+(?P<logger>[\w:.-]+):\s?(?P<message>.*)$"
)
# structlog's console renderer: `2026-10-19 12:51:57 [warning  ] message key=value`.
_CONSOLE_LINE = re.compile(r"^\d{4}-\d\d-\d\d[ T][\d:.]+\s+\[(?P<level>[a-z]+)\s*\]\s+(?P<message>.*)$")
# What Python prints itself: `path.py:5: SomeWarning: text`, `ValueError: text`, a traceback's first line.
_PYTHON_PROBLEM = re.compile(r"^(?:\S+:\d+: )?(?P<kind>[A-Z]\w*(?:Warning|Error|Exception)): ")
_TRACEBACK_START = "Traceback (most recent call last)"
# A JSON record's multi-line detail, printed under its line rather than squeezed into it.
_DETAIL_KEYS = ("exception", "exc_info", "stack", "stack_info", "traceback")
# Keys a JSON record spends on where it came from, or that the line already shows elsewhere.
_JSON_META_KEYS = frozenset(
    {"event", "message", "msg", "level", "levelname", "logger", "logger_name", "name", "timestamp", "time"}
    | {"lineno", "pathname", "filename", "func_name", "funcName", "module", "process", "thread", "thread_name"}
)


class LogSource(BaseModel):
    """Where an agent's logs are read from."""

    model_config = ConfigDict(frozen=True)

    agent_name: str
    deployment_name: str
    # Kept out of repr: a traceback or a debug print of the source must not show the key.
    api_key: str = Field(repr=False)
    deployments_url: str


async def resolve(agent_name: str) -> LogSource:
    """Find the managed deployment behind the named agent, with the environment's control plane and API key."""
    try:
        settings = config.load_deploy_settings()
    except config.SettingsError as exc:
        raise LogsError(str(exc)) from exc
    return await resolve_source(
        agent_name=agent_name,
        api_key=settings.api_key,
        server_url=settings.deploy_control_plane_url,
        deployments_url=settings.deploy_workflow_deployments_url,
    )


async def resolve_source(
    *,
    agent_name: str,
    api_key: str,
    server_url: str,
    deployments_url: str,
    transport: httpx.AsyncBaseTransport | None = None,
) -> LogSource:
    async with AgentsClient(base_url=server_url, api_key=api_key, transport=transport) as client:
        try:
            agent = await client.get_agent_by_name(agent_name)
            # Decided on the by-name answer: the detail route below does not return `source`, and a built-in
            # outside this workspace is not found there at all.
            if agent.source == "builtin":
                raise LogsError(f"Agent {agent_name} is a built-in agent; its logs are not available.")
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == httpx.codes.NOT_FOUND:
                raise LogsError(f"No agent named {agent_name} in this workspace.") from exc
            # The body is the server's: strip escapes and newlines so it cannot drive the terminal or fake CLI lines.
            detail = terminal_safe(exc.response.text).strip()
            message = f"Failed to look up agent {agent_name} (HTTP {exc.response.status_code})"
            raise LogsError(f"{message}: {detail}" if detail else message) from exc
        # A 200 whose body is not JSON raises JSONDecodeError, a ValueError, from response.json().
        except (httpx.HTTPError, ValidationError, json.JSONDecodeError) as exc:
            raise LogsError(f"Failed to look up agent {agent_name}: {terminal_safe(str(exc))}") from exc

    if not agent.managed:
        raise LogsError(
            f"Agent {agent_name} is served, not deployed: its logs are in the terminal that runs `agents serve`."
        )
    return LogSource(
        agent_name=agent.agent_name,
        deployment_name=agent.deployment_name,
        api_key=api_key,
        deployments_url=deployments_url,
    )


async def read(source: LogSource, *, lines: int, transport: httpx.AsyncBaseTransport | None = None) -> list[LogLine]:
    """The last ``lines`` lines, oldest first."""
    async with _client(source, transport) as client:
        newest_first = await _latest(client, source, lines=lines)
    return [_line(entry) for entry in reversed(newest_first)]


async def follow(
    source: LogSource,
    *,
    lines: int,
    interval_seconds: float = _FOLLOW_INTERVAL_SECONDS,
    transport: httpx.AsyncBaseTransport | None = None,
) -> AsyncIterator[LogLine]:
    """The last ``lines`` lines, then every new line as it is written, until cancelled.

    Each poll reads forward from one microsecond past the newest line printed, and pages on with the API's
    own cursor, which repeats no entry, so entries sharing a timestamp inside a poll are not skipped.
    """
    async with _client(source, transport) as client:
        entries = list(reversed(await _latest(client, source, lines=lines)))
        for entry in entries:
            yield _line(entry)
        after = _after_last(entries)
        while True:
            await asyncio.sleep(interval_seconds)
            cursor: str | None = None
            while True:
                page = await _page(client, source, order="asc", limit=runtime_logs.MAX_PAGE, after=after, cursor=cursor)
                for entry in page.results:
                    yield _line(entry)
                after = _after_last(page.results) or after
                # A page with more behind it is read at once; otherwise wait for new lines. An empty page
                # can still carry a cursor (the route drops undated lines), so it waits too.
                if page.next_cursor is None or not page.results:
                    break
                cursor = page.next_cursor


async def _latest(client: _InternalHTTPClient, source: LogSource, *, lines: int) -> list[LogEntry]:
    """The newest ``lines`` entries, newest first, read a page at a time."""
    entries: list[LogEntry] = []
    cursor: str | None = None
    while len(entries) < lines:
        limit = min(lines - len(entries), runtime_logs.MAX_PAGE)
        page = await _page(client, source, order="desc", limit=limit, cursor=cursor)
        entries.extend(page.results)
        if page.next_cursor is None or not page.results:
            break
        cursor = page.next_cursor
    return entries[:lines]


def _after_last(oldest_first: list[LogEntry]) -> datetime | None:
    """Where to read on after these lines.

    One microsecond past the newest one, as the platform shifts its own cursors, so that line is not
    read again. None when no line has a time, which reads the window from the start.
    """
    stamps = [entry.timestamp for entry in oldest_first if entry.timestamp is not None]
    if not stamps:
        return None
    return max(stamps) + timedelta(microseconds=1)


def logs_command(source: LogSource) -> str:
    """The equivalent request, for when the CLI could not make it."""
    return runtime_logs.logs_command(source.deployments_url, source.deployment_name)


def _line(entry: LogEntry) -> LogLine:
    return parse_line(text=terminal_safe(entry.body).rstrip(), created_at=entry.timestamp, stream=entry.stream)


def _terminal_safe_json(value: JsonValue) -> JsonValue:
    # Newlines go too: a message or field printed on one line must not be able to forge a line under it.
    if isinstance(value, str):
        return terminal_safe(value)
    if isinstance(value, list):
        return [_terminal_safe_json(item) for item in value]
    if isinstance(value, dict):
        return {terminal_safe(key): _terminal_safe_json(item) for key, item in value.items()}
    return value


def parse_line(*, text: str, created_at: datetime | None, stream: str | None) -> LogLine:
    """Read the level, logger, message and fields out of one line, whichever format it is in."""
    plain = LogLine(created_at=created_at, stream=stream, text=text, message=text)
    if text.startswith("{"):
        try:
            record = json.loads(text)
        except ValueError:
            return plain
        if not isinstance(record, dict):
            return plain
        # The line was made terminal-safe as text, but JSON can spell an escape as `\u001b`, which decoding
        # turns back into a real one. Clean every decoded string, keys and nested values included.
        # Only a traceback keeps its newlines: it is printed as a block under the line, which is its place.
        record = {
            terminal_safe(key): (
                terminal_safe(value, keep_newlines=True)
                if key in _DETAIL_KEYS and isinstance(value, str)
                else _terminal_safe_json(value)
            )
            for key, value in record.items()
        }
        message = record.get("event", record.get("message", record.get("msg")))
        level = record.get("level", record.get("levelname"))
        logger = record.get("logger", record.get("logger_name", record.get("name")))
        details = [record[key] for key in _DETAIL_KEYS if isinstance(record.get(key), str) and record[key].strip()]
        return plain.model_copy(
            update={
                "message": message if isinstance(message, str) else text,
                "level": parse_level(level) if isinstance(level, str) else None,
                "logger": logger if isinstance(logger, str) else None,
                "fields": {
                    key: value
                    for key, value in record.items()
                    if key not in _JSON_META_KEYS and not (key in _DETAIL_KEYS and isinstance(value, str))
                },
                # Already terminal-safe: the record was cleaned above, its traceback keys with their newlines.
                "detail": "\n".join(details).rstrip() if details else None,
            }
        )
    if match := _TRACING_LINE.match(text):
        return plain.model_copy(
            update={
                "level": parse_level(match["level"]),
                "logger": match["logger"],
                "message": match["message"],
            }
        )
    if match := _CONSOLE_LINE.match(text):
        level = parse_level(match["level"])
        if level is not None:
            return plain.model_copy(update={"level": level, "message": match["message"]})
    if text.startswith(_TRACEBACK_START):
        return plain.model_copy(update={"level": Level.ERROR})
    if match := _PYTHON_PROBLEM.match(text):
        return plain.model_copy(update={"level": Level.WARNING if match["kind"].endswith("Warning") else Level.ERROR})
    return plain


def _client(source: LogSource, transport: httpx.AsyncBaseTransport | None) -> _InternalHTTPClient:
    return runtime_logs.client(
        deployments_url=source.deployments_url, api_key=source.api_key, timeout_seconds=30.0, transport=transport
    )


async def _page(
    client: _InternalHTTPClient,
    source: LogSource,
    *,
    order: LogOrder,
    limit: int,
    after: datetime | None = None,
    cursor: str | None = None,
) -> LogsPage:
    try:
        return await runtime_logs.read_page(
            client, source.deployment_name, order=order, limit=limit, after=after, cursor=cursor
        )
    except httpx.HTTPStatusError as exc:
        detail = terminal_safe(exc.response.text).strip()
        # Matched case-insensitively: the wording is Koyeb's, relayed through the Workflows API.
        if exc.response.status_code == httpx.codes.FAILED_DEPENDENCY and "retention" in detail.lower():
            raise LogRetentionError(
                f"Cannot read the logs of {source.agent_name}: it was deployed before the start of your "
                "organization's log retention window, and the platform refuses to read logs that start "
                "outside it, even the recent ones. Deploy it again with `agents deploy` to start a new log "
                "stream inside the window."
            ) from exc
        message = f"Failed to read the logs of {source.agent_name} (HTTP {exc.response.status_code})"
        raise LogsError(f"{message}: {detail}" if detail else message) from exc
    # InvalidURL is not an HTTPError: a malformed AGENTS_SDK_DEPLOY_WORKFLOW_DEPLOYMENTS_URL lands there.
    except (httpx.HTTPError, httpx.InvalidURL, ValidationError) as exc:
        raise LogsError(f"Failed to read the logs of {source.agent_name}: {terminal_safe(str(exc))}") from exc
