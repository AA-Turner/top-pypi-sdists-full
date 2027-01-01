from __future__ import annotations

import logging
import re
from abc import ABC, abstractmethod
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from datetime import timedelta
from typing import Any, Generic

import pandas as pd
import sqlalchemy as sa
from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import URL, Connection, Engine, ExecutionContext
from sqlalchemy.engine.interfaces import DBAPICursor
from sqlalchemy.sql import Selectable
from sqlalchemy.sql.base import Executable
from sqlalchemy.sql.elements import TextClause

from elementary_runtime.warehouses import query_utils
from elementary_runtime.warehouses.classification import classify_errors
from elementary_runtime.warehouses.clients.base import (
    ParamsT,
    WarehouseClient,
)
from elementary_runtime.warehouses.exceptions import (
    WarehouseAuthenticationError,
    WarehousePermissionError,
    WarehouseQueryTimeoutError,
    WarehouseUnsupportedConfigError,
)
from elementary_runtime.warehouses.query_execution import (
    ELEMENTARY_QUERY_TYPE_EXECUTION_OPTION,
    WarehouseStatement,
)
from elementary_runtime.warehouses.types import ElementaryComponent

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class EngineSettings:
    pool_size: int = 15
    max_overflow: int = 2
    pool_timeout: int = 120
    pool_recycle: int = 3600
    echo: bool = False


class SQLAlchemyWarehouseClient(Generic[ParamsT], WarehouseClient[ParamsT], ABC):
    _AUTHENTICATION_ERROR_PATTERNS: tuple[re.Pattern[str], ...] = ()
    _PERMISSION_ERROR_PATTERNS: tuple[re.Pattern[str], ...] = ()
    _UNSUPPORTED_CONFIG_PATTERNS: tuple[re.Pattern[str], ...] = ()
    _TIMEOUT_ERROR_PATTERNS: tuple[re.Pattern[str], ...] = ()

    def __init__(
        self,
        params: ParamsT,
        *,
        component: ElementaryComponent = ElementaryComponent.RUNTIME,
        engine_settings: EngineSettings | None = None,
    ) -> None:
        super().__init__(params, component=component)
        self._engine_settings = engine_settings or EngineSettings()
        self._engine: Engine | None = None

    @property
    def concurrency_supported(self) -> bool:
        return True

    @abstractmethod
    def _get_connection_url(self) -> URL | str: ...

    def _get_extra_engine_args(self) -> dict[str, Any]:
        return {}

    def _set_connection_timeout(self, conn: Connection, timeout: timedelta) -> None:
        logger.warning(
            f"Skipping statement timeout for {self.warehouse}: "
            f"this client does not implement one"
        )

    def _prepare_query(
        self,
        query: str | Selectable | TextClause,
        elementary_query_type: str | None,
    ) -> Executable:
        prepared_query = text(query) if isinstance(query, str) else query
        if not isinstance(prepared_query, Executable):
            raise TypeError("Warehouse query must be an executable SQL statement")
        if elementary_query_type is not None:
            prepared_query = prepared_query.execution_options(
                **{ELEMENTARY_QUERY_TYPE_EXECUTION_OPTION: elementary_query_type}
            )
        return prepared_query

    def _add_metadata_comment_to_query(
        self,
        conn: Connection,
        cursor: Any,
        statement: str,
        parameters: Any,
        context: ExecutionContext | None,
        executemany: bool,
    ) -> tuple[str, Any]:
        statement_with_metadata = query_utils.add_metadata_comment_to_query(
            statement, component=self._component
        )
        return statement_with_metadata, parameters

    def _execute_with_elementary_query_tags(
        self,
        cursor: DBAPICursor,
        statement: str,
        parameters: Sequence[object] | Mapping[str, object] | None,
        context: ExecutionContext,
    ) -> bool | None:
        query_type = context.execution_options.get(
            ELEMENTARY_QUERY_TYPE_EXECUTION_OPTION
        )
        if query_type is not None:
            raise NotImplementedError(
                f"{self.warehouse} does not support Elementary query types"
            )
        return None

    def _create_engine(self) -> Engine:
        url = self._get_connection_url()
        extra_engine_args = self._get_extra_engine_args()
        settings = self._engine_settings

        engine = create_engine(
            url,
            pool_size=settings.pool_size,
            max_overflow=settings.max_overflow,
            pool_timeout=settings.pool_timeout,
            pool_recycle=settings.pool_recycle,
            echo=settings.echo,
            **extra_engine_args,
        )

        event.listen(
            engine,
            "before_cursor_execute",
            self._add_metadata_comment_to_query,
            retval=True,
        )
        event.listen(engine, "do_execute", self._execute_with_elementary_query_tags)
        return engine

    @classify_errors
    def open(self) -> None:
        if self._is_open:
            return
        self._engine = self._create_engine()
        super().open()

    def close(self) -> None:
        if self._engine:
            self._engine.dispose()
        super().close()

    def _classify_error(self, error: Exception) -> Exception | None:
        error_str = str(error)

        if any(pattern.search(error_str) for pattern in self._TIMEOUT_ERROR_PATTERNS):
            return WarehouseQueryTimeoutError(error_str)

        if any(
            pattern.search(error_str) for pattern in self._AUTHENTICATION_ERROR_PATTERNS
        ):
            return WarehouseAuthenticationError(error_str)

        if any(
            pattern.search(error_str) for pattern in self._PERMISSION_ERROR_PATTERNS
        ):
            return WarehousePermissionError(error_str)

        if any(
            pattern.search(error_str) for pattern in self._UNSUPPORTED_CONFIG_PATTERNS
        ):
            return WarehouseUnsupportedConfigError(error_str)

        return None

    @classify_errors
    def connect(self) -> Connection:
        self._ensure_open()
        if not self._engine:
            raise RuntimeError("Engine not initialized after open!")

        return self._engine.connect()

    @classify_errors
    def run_query(
        self,
        query: str | Selectable | TextClause,
        params: dict[str, Any] | None = None,
        timeout: timedelta | None = None,
        elementary_query_type: str | None = None,
    ) -> pd.DataFrame:
        prepared_query = self._prepare_query(query, elementary_query_type)

        with self.connect() as conn:
            if timeout:
                self._set_connection_timeout(conn, timeout)
            result = conn.execute(prepared_query, params or {})
            columns = list(result.keys())
            rows = result.fetchall()
            frame: pd.DataFrame = pd.DataFrame(rows, columns=columns)
            return frame

    @classify_errors
    def run_query_chunks(
        self,
        query: str | Selectable | TextClause,
        chunk_size: int = 1_000,
        params: dict[str, Any] | None = None,
        timeout: timedelta | None = None,
        elementary_query_type: str | None = None,
    ) -> Iterator[pd.DataFrame]:
        if chunk_size <= 0:
            raise ValueError("chunk_size must be positive")
        prepared_query = self._prepare_query(query, elementary_query_type)

        with self.connect() as conn:
            if timeout:
                self._set_connection_timeout(conn, timeout)
            result = conn.execute(prepared_query, params or {})
            columns = list(result.keys())
            while True:
                rows = result.fetchmany(chunk_size)
                if not rows:
                    break
                yield pd.DataFrame(rows, columns=columns)

    @classify_errors
    def execute_statements(
        self,
        statements: Sequence[WarehouseStatement],
        timeout: timedelta | None = None,
    ) -> None:
        if not statements:
            return

        prepared_statements = [
            self._prepare_query(statement.statement, statement.elementary_query_type)
            for statement in statements
        ]
        with self.connect() as conn:
            if timeout:
                self._set_connection_timeout(conn, timeout)
            for prepared_statement in prepared_statements:
                conn.execute(prepared_statement)

    @classify_errors
    def fetch_columns(self, schema_name: str, table_name: str) -> list[str]:
        self._ensure_open()
        if not self._engine:
            raise RuntimeError("Engine not initialized after open!")

        insp = sa.inspect(self._engine)
        columns = insp.get_columns(table_name.lower(), schema=schema_name.lower())
        return [str(col["name"]).lower() for col in columns]
