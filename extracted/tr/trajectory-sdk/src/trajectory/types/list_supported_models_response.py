# File generated from our OpenAPI spec by Spotless. See CONTRIBUTING.md for details.

from __future__ import annotations

from typing import Literal, TypeAlias

from trajectory._models import BaseModel
from trajectory.types.base_model_slug import BaseModelSlug

InputModality: TypeAlias = Literal["text", "image"]


class ModelPricing(BaseModel):
  input: float

  output: float

  train: float | None = None
  """
    Price of each token a training step trains on. Training runs also pay the input and
    output prices for the tokens their rollouts sample. Null for models that cannot be
    trained.
    """


class SupportedModelInfo(BaseModel):
  base_model_slug: BaseModelSlug

  model_name: str

  supports_generations: bool = True
  """Supports generation APIs."""

  supports_decisions: bool = False
  """Supports the decisions API."""

  pricing: ModelPricing

  checkpoint: str | None = None
  """
    Upstream checkpoint that runs and trains this model, when Trajectory hosts it. It can
    differ from base_model_slug, for example a vision-language build of the same weights.
    Null for models served by an external API.
    """

  max_context_tokens: int | None = None
  """
    Largest prompt plus completion, in tokens, a single sampling call accepts. Null when the
    provider sets the limit.
    """

  input_modalities: list[InputModality]
  """Content parts the model accepts; image marks vision models."""


class ListSupportedModelsResponse(BaseModel):
  items: list[SupportedModelInfo]
