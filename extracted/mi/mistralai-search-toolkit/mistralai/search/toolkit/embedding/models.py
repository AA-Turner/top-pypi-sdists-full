"""Embedding model abstraction — data models for vector types and embedding models."""

from enum import StrEnum
from typing import Annotated, Literal, Protocol, Union, runtime_checkable

from pydantic import BaseModel, Field, model_validator

from mistralai.search.toolkit.embedding.errors import DimensionMismatchError

_DTYPE_FLOAT16_API = "float16"
_DTYPE_FLOAT32_API = "float32"

# Upper bound on embedding dimensions. Bounds the one numeric value interpolated
# into pgvector DDL (``halfvec(N)`` / ``vector(N)``) and rejects absurd configs
# early rather than at CREATE TABLE time.
_MAX_EMBEDDING_DIMENSIONS = 4096


class VectorDType(StrEnum):
    FLOAT16 = _DTYPE_FLOAT16_API
    FLOAT32 = _DTYPE_FLOAT32_API


class DistanceMetric(StrEnum):
    COSINE = "cosine"
    INNER_PRODUCT = "inner_product"
    L2 = "l2"


class EmbeddingModelType(StrEnum):
    """Discriminator for the :data:`EmbeddingModel` union."""

    MISTRAL = "mistral"
    CUSTOM = "custom"


@runtime_checkable
class VectorConfig(Protocol):
    """Protocol for vector storage configuration."""

    dtype: VectorDType
    dimensions: int
    distance_metric: DistanceMetric


class MistralEmbeddingModel(BaseModel):
    type: Literal["mistral"] = "mistral"
    name: str
    dtype: VectorDType = VectorDType.FLOAT16
    dimensions: int = Field(ge=1, le=_MAX_EMBEDDING_DIMENSIONS)
    distance_metric: DistanceMetric = DistanceMetric.COSINE

    @model_validator(mode="after")
    def _validate_preset_dimensions(self) -> "MistralEmbeddingModel":
        preset = _NAME_TO_PRESET.get(self.name)
        if preset is not None and self.dimensions != preset.dimensions:
            raise DimensionMismatchError(expected=preset.dimensions, actual=self.dimensions)
        return self


class CustomEmbeddingModel(BaseModel):
    type: Literal["custom"] = "custom"
    name: str
    dtype: VectorDType = VectorDType.FLOAT16
    dimensions: int = Field(ge=1, le=_MAX_EMBEDDING_DIMENSIONS)
    distance_metric: DistanceMetric = DistanceMetric.COSINE


EmbeddingModel = Annotated[Union[MistralEmbeddingModel, CustomEmbeddingModel], Field(discriminator="type")]


class MistralEmbeddingPreset(StrEnum):
    MISTRAL_EMBED_DIM_1024 = "mistral_embed"
    MISTRAL_EMBED_DIM_256 = "mistral_embed_dim256"
    MISTRAL_EMBED_DIM_128 = "mistral_embed_dim128"

    @property
    def full_model_name(self) -> str:
        return _PRESETS[self][0]

    @property
    def dimensions(self) -> int:
        return _PRESETS[self][1]

    @property
    def distance_metric(self) -> DistanceMetric:
        return _PRESETS[self][2]

    @classmethod
    def from_name(cls, name: str) -> "MistralEmbeddingPreset":
        """Resolve a preset from its enum value, full model name, or short name."""
        try:
            return cls(name)
        except ValueError:
            preset = _NAME_TO_PRESET.get(name)
            if preset is not None:
                return preset
            raise ValueError(
                f"Unknown embedding model: {name!r}. Use a preset name ({list(cls)}) or a full model name."
            )

    def build_embedding_model(
        self,
        *,
        dtype: VectorDType | None = None,
        distance_metric: DistanceMetric | None = None,
    ) -> MistralEmbeddingModel:
        """Build a :class:`MistralEmbeddingModel` from this preset.

        ``dtype`` defaults to :attr:`VectorDType.FLOAT16` when ``None``.
        ``distance_metric`` defaults to the preset's metric when ``None``;
        passing a value overrides the preset default.
        """
        return MistralEmbeddingModel(
            name=self.full_model_name,
            dtype=dtype if dtype is not None else VectorDType.FLOAT16,
            dimensions=self.dimensions,
            distance_metric=distance_metric if distance_metric is not None else self.distance_metric,
        )


_PRESETS: dict[MistralEmbeddingPreset, tuple[str, int, DistanceMetric]] = {
    MistralEmbeddingPreset.MISTRAL_EMBED_DIM_1024: ("mistral-embed", 1024, DistanceMetric.COSINE),
    MistralEmbeddingPreset.MISTRAL_EMBED_DIM_256: ("mistral-embed-dim256-2510", 256, DistanceMetric.COSINE),
    MistralEmbeddingPreset.MISTRAL_EMBED_DIM_128: ("mistral-embed-dim128-2510", 128, DistanceMetric.COSINE),
}

_NAME_TO_PRESET: dict[str, MistralEmbeddingPreset] = {
    full_name: preset for preset, (full_name, _dim, _metric) in _PRESETS.items()
}
_NAME_TO_PRESET.update({preset.value: preset for preset in MistralEmbeddingPreset})
