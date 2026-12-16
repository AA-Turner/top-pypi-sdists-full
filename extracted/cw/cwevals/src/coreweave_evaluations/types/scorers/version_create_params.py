# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

from typing import Dict, List, Optional
from typing_extensions import Literal, Required, TypedDict

__all__ = [
    "VersionCreateParams",
    "Implementation",
    "ImplementationCode",
    "ImplementationEndpoint",
    "ImplementationModel",
    "ImplementationPrompt",
]


class VersionCreateParams(TypedDict, total=False):
    namespace: str
    """Namespace that assigned the scope reference."""

    scope_id: str
    """For wandb, use the internal W&B project ID.

    Resolve an entity/project path with GET /v1/namespaces/wandb/projects/resolve.
    Percent-encode reserved characters so the reference occupies one URL path
    segment. Only printable ASCII is accepted.
    """

    allowed_target_kinds: Required[List[Literal["case", "comparison", "trajectory"]]]
    """
    Kinds of resource this scorer version can score: individual cases, comparisons,
    or trajectories.
    """

    name: Required[str]
    """Name of this scoring specification, such as accuracy or relevance.

    Leading and trailing whitespace are not allowed.
    """

    value_type: Required[Literal["null", "boolean", "integer", "number", "string", "json"]]
    """JSON type that every score recorded with this scorer version must use."""

    description: Optional[str]
    """Human-readable explanation of what this scorer version measures."""

    higher_is_better: Optional[bool]
    """Whether higher scores are better.

    Only boolean, integer, and number scorers accept it. For a boolean scorer, true
    counts as higher than false.
    """

    implementation: Implementation
    """
    What produces this scorer version's scores, such as a prompted model or a
    function. The service stores it and never runs it or fetches its URIs. At most
    16 KiB after normalization for storage.
    """


class ImplementationCode(TypedDict, total=False):
    """Source of a function scorer."""

    uri: Required[str]
    """Absolute URI of the source, such as a repository URL."""

    ref: str
    """Revision of the source, such as a git commit."""


class ImplementationEndpoint(TypedDict, total=False):
    """Remote scorer service."""

    uri: Required[str]
    """Absolute URI of the scorer service. The service never calls it."""


class ImplementationModel(TypedDict, total=False):
    """Model that a judge prompts."""

    name: Required[str]
    """Model name, such as claude-opus-5-5."""

    provider: str
    """Model provider, such as anthropic."""


class ImplementationPrompt(TypedDict, total=False):
    """Prompt that a judge sends."""

    digest: str
    """Lowercase hex SHA-256 digest of the prompt."""

    text: str
    """Prompt text. The whole implementation must fit in 16 KiB."""

    uri: str
    """Absolute URI where the prompt is kept."""


class Implementation(TypedDict, total=False):
    """
    What produces this scorer version's scores, such as a prompted model or a function. The service stores it and never runs it or fetches its URIs. At most 16 KiB after normalization for storage.
    """

    kind: Required[Literal["llm_judge", "code", "endpoint", "human", "other"]]
    """
    What produces the scores: a prompted model (llm_judge), a function (code), a
    remote scorer service (endpoint), human labelers (human), or anything else
    (other). llm_judge requires model, code requires code, and endpoint requires
    endpoint.
    """

    attributes: Dict[str, object]
    """Any other details. Numbers keep their exact text."""

    code: ImplementationCode
    """Source of a function scorer."""

    display_name: str
    """Name to show for this implementation."""

    endpoint: ImplementationEndpoint
    """Remote scorer service."""

    model: ImplementationModel
    """Model that a judge prompts."""

    parameters: Dict[str, object]
    """Run settings, such as temperature or max tokens. Numbers keep their exact text."""

    prompt: ImplementationPrompt
    """Prompt that a judge sends."""

    revision: str
    """The producer's own revision label, such as a git commit or a prompt revision."""
