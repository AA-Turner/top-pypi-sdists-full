from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.sql.elements import TextClause

ELEMENTARY_QUERY_TYPE_EXECUTION_OPTION = "elementary_query_type"


@dataclass(frozen=True)
class WarehouseStatement:
    statement: str | TextClause
    elementary_query_type: str | None = None
