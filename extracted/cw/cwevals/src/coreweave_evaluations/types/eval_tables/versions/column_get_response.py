# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from typing import List, Optional
from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["ColumnGetResponse", "DatasetField", "Scorer"]


class DatasetField(BaseModel):
    name: str

    source: Literal["input", "output"]

    value_type: Literal["null", "boolean", "integer", "number", "string", "json"]
    """json may represent an extension-backed field or an ordinary JSON field."""

    extension_schema_version: Optional[int] = None
    """Extension schema version. Omitted for ordinary fields."""

    extension_type: Optional[
        Literal[
            "wandb-image",
            "wandb-audio",
            "wandb-video",
            "wandb-html",
            "wandb-bokeh",
            "wandb-object3d",
            "wandb-molecule",
            "wandb-image-list",
        ]
    ] = None
    """Extension schema type. Omitted for ordinary fields."""


class Scorer(BaseModel):
    higher_is_better: Optional[bool] = None
    """
    Whether higher scores in this column are better, from the selected scorer
    version. Null when that version does not set it, so its scores have no
    direction.
    """

    name: str

    scorer_id: str

    scorer_version_id: str

    value_type: Literal["boolean", "integer", "number", "string"]


class ColumnGetResponse(BaseModel):
    case_count: int
    """Rows in the version's frozen DatasetVersion."""

    dataset_fields: List[DatasetField]

    evaluation_id: str

    evaluation_version_id: str

    scorers: List[Scorer]
