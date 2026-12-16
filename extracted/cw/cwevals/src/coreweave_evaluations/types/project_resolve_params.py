# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

from typing_extensions import Required, TypedDict

__all__ = ["ProjectResolveParams"]


class ProjectResolveParams(TypedDict, total=False):
    namespace: str
    """Namespace that owns the project."""

    project: Required[str]
    """W&B project path in the form entity/project."""
