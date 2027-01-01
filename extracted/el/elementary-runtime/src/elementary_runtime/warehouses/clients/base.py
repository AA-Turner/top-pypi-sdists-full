from __future__ import annotations

import logging
import types
from abc import ABC, abstractmethod
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path
from typing import Any, Generic, Self

import pandas as pd
from sqlalchemy.sql import Selectable
from sqlalchemy.sql.elements import TextClause
from tenacity import RetryCallState, Retrying, stop_after_attempt, wait_exponential
from typing_extensions import TypeVar

from elementary_runtime.warehouses.types import ElementaryComponent

logger = logging.getLogger(__name__)

_CHECK_CONNECTION_MAX_ATTEMPTS = 3
_CHECK_CONNECTION_WAIT_MULTIPLIER = 1
_CHECK_CONNECTION_WAIT_MAX = 5


@dataclass(frozen=True)
class BaseConnectionParams(ABC):
    @property
    @abstractmethod
    def database_name(self) -> str | None: ...

    @property
    @abstractmethod
    def schema_name(self) -> str | None: ...


def _log_check_connection_retry(retry_state: RetryCallState) -> None:
    error = retry_state.outcome.exception() if retry_state.outcome else None
    next_sleep = retry_state.next_action.sleep if retry_state.next_action else 0
    logger.warning(
        f"Error checking connection to warehouse on attempt "
        f"{retry_state.attempt_number}: {error}. "
        f"Retrying in {next_sleep} seconds...",
        exc_info=error,
    )


ParamsT = TypeVar(
    "ParamsT",
    bound=BaseConnectionParams,
    default=BaseConnectionParams,
    covariant=True,
)


class WarehouseClient(Generic[ParamsT], ABC):
    def __init__(
        self,
        params: ParamsT,
        *,
        component: ElementaryComponent = ElementaryComponent.RUNTIME,
    ) -> None:
        self._params = params
        self._component = component
        self._is_open: bool = False

    def open(self) -> None:
        self._is_open = True

    def close(self) -> None:
        self._is_open = False

    def _ensure_open(self) -> None:
        if not self._is_open:
            self.open()

    def __enter__(self) -> Self:
        self.open()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: types.TracebackType | None,
    ) -> None:
        self.close()

    @property
    def database_name(self) -> str | None:
        return self._params.database_name

    @property
    def schema_name(self) -> str | None:
        return self._params.schema_name

    @property
    @abstractmethod
    def warehouse(self) -> str: ...

    @property
    @abstractmethod
    def concurrency_supported(self) -> bool: ...

    @property
    def supports_statement_timeout(self) -> bool:
        return False

    @abstractmethod
    def run_query(
        self,
        query: str | Selectable | TextClause,
        params: dict[str, Any] | None = None,
        timeout: timedelta | None = None,
        elementary_query_type: str | None = None,
    ) -> pd.DataFrame: ...

    def run_query_chunks(
        self,
        query: str | Selectable | TextClause,
        chunk_size: int = 1_000,
        params: dict[str, Any] | None = None,
        timeout: timedelta | None = None,
        elementary_query_type: str | None = None,
    ) -> Iterator[pd.DataFrame]:
        raise NotImplementedError

    def stream_query_chunks_to_csv(
        self,
        query: str | Selectable | TextClause,
        output_path: Path,
        transform_chunk: Callable[[pd.DataFrame], pd.DataFrame] | None = None,
        *,
        chunk_size: int = 1_000,
        params: dict[str, Any] | None = None,
        timeout: timedelta | None = None,
        escapechar: str | None = None,
        elementary_query_type: str | None = None,
    ) -> bool:
        """
        Stream the query results into a CSV file.
        Returns True if at least one non-empty row was written, False otherwise.
        """
        header_written = False
        for chunk_df in self.run_query_chunks(
            query,
            chunk_size=chunk_size,
            params=params,
            timeout=timeout,
            elementary_query_type=elementary_query_type,
        ):
            if chunk_df.empty:
                continue
            out_chunk = transform_chunk(chunk_df) if transform_chunk else chunk_df
            out_chunk.to_csv(
                output_path,
                index=False,
                mode="a" if header_written else "w",
                header=not header_written,
                escapechar=escapechar,
            )
            header_written = True
        return header_written

    def fetch_columns(self, schema_name: str, table_name: str) -> list[str]:
        raise NotImplementedError

    def check_connection(self) -> bool:
        try:
            for attempt in Retrying(
                reraise=True,
                stop=stop_after_attempt(_CHECK_CONNECTION_MAX_ATTEMPTS),
                wait=wait_exponential(
                    multiplier=_CHECK_CONNECTION_WAIT_MULTIPLIER,
                    max=_CHECK_CONNECTION_WAIT_MAX,
                ),
                before_sleep=_log_check_connection_retry,
            ):
                with attempt:
                    self.run_query("SELECT 1")
            return True
        except Exception as error:
            logger.error(
                f"Error checking connection to warehouse after "
                f"{_CHECK_CONNECTION_MAX_ATTEMPTS} attempts: {error}",
                exc_info=True,
            )
            return False
