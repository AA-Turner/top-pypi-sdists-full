from __future__ import annotations

import re
from typing import AsyncIterator, NoReturn

from chalk.sql._internal.sql_source import BaseSQLSource, SQLSourceKind

ICEBERG_WRITE_ONLY_MESSAGE = "Iceberg sources are write-only; use IcebergWriteTo to write query output"


def validate_iceberg_source_name(name: str) -> None:
    if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name) is None:
        raise ValueError(
            "IcebergSource name must be a non-empty identifier with only ASCII letters, digits, and underscores, "
            + "starting with a letter or underscore"
        )


class IcebergSource(BaseSQLSource):
    """An Iceberg catalog integration that offline and scheduled queries can write to.

    Configure the integration on the Data Sources page, then refer to it by name here
    and pick the destination table with `IcebergWriteTo`. The source is write-only.
    Only Iceberg REST catalogs are supported for now; other catalog types are not
    supported yet.

    Parameters
    ----------
    name
        The integration's name on the Data Sources page: ASCII letters, digits and
        underscores, not starting with a digit.

    Examples
    --------
    >>> from chalk.integrations import IcebergSource
    >>> lake = IcebergSource(name="lake")
    """

    kind = SQLSourceKind.iceberg
    _uses_sqlalchemy = False

    def __init__(self, name: str):
        validate_iceberg_source_name(name)
        super().__init__(name=name, engine_args=None, async_engine_args=None, permission_tags=None)

    def _recreate_integration_variables(self) -> dict[str, str]:
        return {}

    def _reject_read(self, *args: object, **kwargs: object) -> NoReturn:
        raise NotImplementedError(ICEBERG_WRITE_ONLY_MESSAGE)

    query = _reject_read
    query_string = _reject_read
    query_sql_file = _reject_read
    execute_query = _reject_read
    execute_query_raw = _reject_read
    execute_query_efficient_raw = _reject_read
    raw_query = _reject_read
    warm_up = _reject_read
    raw_session = _reject_read
    get_engine = _reject_read
    get_async_engine = _reject_read
    local_engine_url = _reject_read
    async_local_engine_url = _reject_read
    get_sqlglot_dialect = _reject_read
    get_sqlalchemy_dialect = _reject_read

    async def async_execute_query(self, *args: object, **kwargs: object) -> AsyncIterator[NoReturn]:
        yield self._reject_read()
