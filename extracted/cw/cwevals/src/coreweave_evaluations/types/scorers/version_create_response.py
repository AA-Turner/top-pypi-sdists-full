# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from typing import Dict, List, Optional
from datetime import datetime
from typing_extensions import Literal

from ..._models import BaseModel

__all__ = [
    "VersionCreateResponse",
    "Implementation",
    "ImplementationCode",
    "ImplementationEndpoint",
    "ImplementationModel",
    "ImplementationPrompt",
    "LatestReview",
]


class ImplementationCode(BaseModel):
    """Source of a function scorer."""

    uri: str
    """Absolute URI of the source, such as a repository URL."""

    ref: Optional[str] = None
    """Revision of the source, such as a git commit."""


class ImplementationEndpoint(BaseModel):
    """Remote scorer service."""

    uri: str
    """Absolute URI of the scorer service. The service never calls it."""


class ImplementationModel(BaseModel):
    """Model that a judge prompts."""

    name: str
    """Model name, such as claude-opus-5-5."""

    provider: Optional[str] = None
    """Model provider, such as anthropic."""


class ImplementationPrompt(BaseModel):
    """Prompt that a judge sends."""

    digest: Optional[str] = None
    """Lowercase hex SHA-256 digest of the prompt."""

    text: Optional[str] = None
    """Prompt text. The whole implementation must fit in 16 KiB."""

    uri: Optional[str] = None
    """Absolute URI where the prompt is kept."""


class Implementation(BaseModel):
    """Absent when the version has no implementation."""

    kind: Literal["llm_judge", "code", "endpoint", "human", "other"]
    """
    What produces the scores: a prompted model (llm_judge), a function (code), a
    remote scorer service (endpoint), human labelers (human), or anything else
    (other). llm_judge requires model, code requires code, and endpoint requires
    endpoint.
    """

    attributes: Optional[Dict[str, object]] = None
    """Any other details. Numbers keep their exact text."""

    code: Optional[ImplementationCode] = None
    """Source of a function scorer."""

    display_name: Optional[str] = None
    """Name to show for this implementation."""

    endpoint: Optional[ImplementationEndpoint] = None
    """Remote scorer service."""

    model: Optional[ImplementationModel] = None
    """Model that a judge prompts."""

    parameters: Optional[Dict[str, object]] = None
    """Run settings, such as temperature or max tokens. Numbers keep their exact text."""

    prompt: Optional[ImplementationPrompt] = None
    """Prompt that a judge sends."""

    revision: Optional[str] = None
    """The producer's own revision label, such as a git commit or a prompt revision."""


class LatestReview(BaseModel):
    """The version's review with the highest commit_id, which is its review state.

    Absent when the version has no reviews.
    """

    commit_id: int
    """Publication commit that recorded the review. A higher commit is a later review."""

    created_at: datetime

    decision: Literal["approved", "rejected"]

    review_id: str


class VersionCreateResponse(BaseModel):
    allowed_target_kinds: List[Literal["case", "comparison", "trajectory"]]

    description: Optional[str] = None

    higher_is_better: Optional[bool] = None
    """Whether higher scores are better.

    Null when the scorer version does not set it, so its scores have no direction.
    """

    name: str

    namespace: Literal["wandb"]
    """Namespace that assigned the scope reference."""

    scope_ref: str

    scorer_id: str

    value_type: Literal["null", "boolean", "integer", "number", "string", "json"]

    version_id: str

    implementation: Optional[Implementation] = None
    """Absent when the version has no implementation."""

    latest_review: Optional[LatestReview] = None
    """The version's review with the highest commit_id, which is its review state.

    Absent when the version has no reviews.
    """
