"""The dataset's column schema, as a raw-mode model receives the columns."""

from __future__ import annotations

from collections.abc import Collection
from typing import TYPE_CHECKING, Any, Protocol, cast

from ..exceptions import APIError, RawModeCheckError

from ..utils.errors import format_exception

if TYPE_CHECKING:
    import requests


class SchemaClient(Protocol):
    """The one ``TraceblocClient`` call :func:`dataset_schema` makes."""

    def get(self, path: str, **kwargs: Any) -> requests.Response: ...


#: The engine's label column (``core/data/constants.py``); it never reaches
#: the model.
LABEL_COLUMN = "label"


#: Where the dataset's column schema is read (``FeatureConfig.load`` too).
SCHEMA_PATH = "dataset/global_meta_data/"


#: The ingestor's bookkeeping columns, which this read and ``FeatureConfig.load`` both drop.
EXCLUDED_COLUMNS = {
    "id",
    "created_at",
    "updated_at",
    "status",
    "data_intent",
    "data_id",
    "filename",
    "extension",
    "annotation",
    "ingestor_id",
}


def dataset_schema(
    client: SchemaClient, dataset_id: str, excluded: Collection[str] = EXCLUDED_COLUMNS
) -> dict[str, Any]:
    """The dataset's columns and their stored types, in schema order, less the
    ingestor bookkeeping columns ``excluded`` (the label is kept).

    Raises :class:`RawModeCheckError` when the schema cannot be read or names no
    column besides the label: the check cannot tell, which is not a pass.
    """
    try:
        response = client.get(
            SCHEMA_PATH, params={"dataset_id": dataset_id}, raise_on_error=False
        )
        schema = response.json().get("schema") if response.status_code == 200 else None
    # Unreachable (APIError 0), not JSON (ValueError), or a body with no ``.get``.
    except (APIError, ValueError, AttributeError) as error:
        # raise_on_error=False: only a 426 (SDK below the API floor) has a status.
        if isinstance(error, APIError) and error.status_code != 0:
            raise
        schema, status = None, format_exception(error)
    else:
        status = f"HTTP {response.status_code}"
    # A JSON object: column name to its stored type.
    stored = cast("dict[str, Any]", schema) if isinstance(schema, dict) else {}
    columns = {
        column: sql_type
        for column, sql_type in stored.items()
        if column not in excluded
    }
    if not [column for column in columns if column != LABEL_COLUMN]:
        raise RawModeCheckError(
            f"Could not read dataset '{dataset_id}''s columns ({status}), so a model "
            "that brings its own data preparation cannot be checked against them. "
            "Try again."
        )
    return columns



def dataset_columns(client: SchemaClient, dataset_id: str) -> list[str]:
    """The dataset's non-label columns, in schema order (see
    :func:`dataset_schema`)."""
    return [c for c in dataset_schema(client, dataset_id) if c != LABEL_COLUMN]

