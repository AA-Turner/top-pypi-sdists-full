"""Parameterized predicates for complete, explicitly selected replacement slices."""

from collections.abc import Mapping, Sequence
from typing import Any


def scope_predicate(
    scopes: Sequence[Mapping[str, str | int]], *, alias: str | None = None
) -> tuple[str, list[Any]]:
    from google.cloud import bigquery as bq

    parameters = []
    alternatives = []
    prefix = f"{alias}." if alias is not None else ""
    for index, scope in enumerate(scopes):
        terms = []
        for position, (column, value) in enumerate(scope.items()):
            name = f"scope_{index}_{position}"
            identifier = column.replace("`", r"\`")
            terms.append(f"{prefix}`{identifier}` = @{name}")
            parameters.append(
                bq.ScalarQueryParameter(name, "STRING" if type(value) is str else "INT64", value)
            )
        alternatives.append("(" + " AND ".join(terms) + ")")
    return "(" + " OR ".join(alternatives) + ")", parameters
