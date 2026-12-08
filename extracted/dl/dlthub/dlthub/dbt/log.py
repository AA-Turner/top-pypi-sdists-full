"""Reads from dbt's log file the reason of a failed command and the seeds that `dbt seed` loaded.

The artifacts do not tell them: a command that stops before any node runs returns its error to its
caller, and `dbt run` overwrites the results of `dbt seed`.
"""

import os
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, Iterator, List, NamedTuple, Optional

from dlt.common import json, logger

LOG_FILE = "dbt.log"
DEFAULT_LOG_PATH = "logs"
LOG_PATH_ENV = "DBT_LOG_PATH"
LOG_FORMAT_FILE_ENV = "DBT_LOG_FORMAT_FILE"
JSON_LOG_FORMAT = "json"
MAIN_ERROR_EVENT_CODE = "Z002"
"""code of dbt's `MainEncounteredError` event"""
SEED_RESULT_EVENT_CODE = "Q016"
"""code of dbt's `LogSeedResult` event, written at info level"""
SEED_LOADED_STATUS = "success"


class DbtLogError(NamedTuple):
    invocation_id: Optional[str]
    message: str


@contextmanager
def json_file_log() -> Iterator[None]:
    """Makes dbt commands started inside write their log file as JSON, which `DbtLog` reads."""
    if LOG_FORMAT_FILE_ENV in os.environ:
        yield
        return
    os.environ[LOG_FORMAT_FILE_ENV] = JSON_LOG_FORMAT
    try:
        yield
    finally:
        os.environ.pop(LOG_FORMAT_FILE_ENV, None)


class DbtLog:
    """The part of dbt's log file written after this object was created."""

    def __init__(self, project_dir: Path) -> None:
        # a relative log path starts at the dbt project, where dbt runs
        self.path = project_dir / os.environ.get(LOG_PATH_ENV, DEFAULT_LOG_PATH) / LOG_FILE
        self._offset = self._size()

    def _size(self) -> int:
        try:
            return self.path.stat().st_size
        except OSError:
            return 0

    def _new_lines(self) -> List[str]:
        # dbt starts a new file when the log grows over its size limit
        offset = self._offset if self._size() >= self._offset else 0
        with self.path.open("r", encoding="utf-8", errors="replace") as log_file:
            log_file.seek(offset)
            return log_file.read().splitlines()

    def _events(self, code: str) -> Iterator[Dict[str, Any]]:
        try:
            lines = self._new_lines()
        except OSError as exc:
            logger.info(f"Could not read dbt's log `{self.path}`: {exc}")
            return
        for line in lines:
            if code not in line:
                continue
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if isinstance(event, dict) and (event.get("info") or {}).get("code") == code:
                yield event

    def errors(self) -> List[DbtLogError]:
        """Errors that stopped dbt commands, oldest first."""
        errors: List[DbtLogError] = []
        for event in self._events(MAIN_ERROR_EVENT_CODE):
            info = event["info"]
            message = (event.get("data") or {}).get("exc") or info.get("msg")
            if message:
                errors.append(DbtLogError(info.get("invocation_id"), str(message).strip()))
        return errors

    def loaded_seeds(self) -> Dict[str, Optional[str]]:
        """The relation each seed was loaded into (`relation_name`), by unique id."""
        seeds: Dict[str, Optional[str]] = {}
        for event in self._events(SEED_RESULT_EVENT_CODE):
            node_info = (event.get("data") or {}).get("node_info") or {}
            unique_id = node_info.get("unique_id")
            if unique_id and node_info.get("node_status") == SEED_LOADED_STATUS:
                seeds[unique_id] = (node_info.get("node_relation") or {}).get("relation_name")
        return seeds
