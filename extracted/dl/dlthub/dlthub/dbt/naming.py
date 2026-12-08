"""How dlt compares and spells the names that dbt gives schemas, relations and columns."""

from typing import Callable

from dlt.common.destination.capabilities import DestinationCapabilitiesContext


def comparison_key(name: str, caps: DestinationCapabilitiesContext) -> str:
    """`name` folded as the destination tells identifiers apart: equal keys are one identifier."""
    if not caps.has_case_sensitive_identifiers:
        name = name.casefold()
    return caps.casefold_identifier(name)


def dlt_spelling(name: str, caps: DestinationCapabilitiesContext) -> str:
    """A schema or relation name spelled as dlt spells a dataset or a table: in lower case where
    the destination folds names or ignores their case (Snowflake, Postgres, DuckDB). Not normalized
    otherwise."""
    return name if caps.generates_case_sensitive_identifiers() else name.lower()


def dbt_column_spelling(name: str, casefold: Callable[[str], str]) -> str:
    """A column name as the destination returned it, spelled as dbt code refers to it.

    A name equal to its folded form was unquoted and is lower cased (Snowflake: `CUSTOMER_ID`).
    `casefold` is `casefold_identifier` of the destination: `str` means names come back as written.
    """
    if casefold is str:
        return name
    return name.lower() if name == casefold(name) else name
