# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

from typing import Optional
from typing_extensions import Required, TypedDict

from ..case_value_param import CaseValueParam

__all__ = ["CaseReviseParams"]


class CaseReviseParams(TypedDict, total=False):
    namespace: str
    """Namespace that assigned the scope reference."""

    scope_id: str
    """For wandb, use the internal W&B project ID.

    Resolve an entity/project path with GET /v1/namespaces/wandb/projects/resolve.
    Percent-encode reserved characters so the reference occupies one URL path
    segment. Only printable ASCII is accepted.
    """

    case_id: Required[str]

    source_version_id: Required[str]

    input: Optional[CaseValueParam]
    """Replacement input. Omit to keep the current input. Send null to clear it."""

    output: Optional[CaseValueParam]
    """Replacement expected output.

    Omit to keep the current output. Send null to clear it.
    """
