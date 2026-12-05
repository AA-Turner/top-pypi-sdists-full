# Manufactured by packages/codegen (`pnpm generate:python`) — edit the generator, not this file.
"""Compatibility types for composio_client.types.toolkit_list_scopes_params."""

from __future__ import annotations

from typing import Literal

from typing_extensions import NotRequired, TypedDict


class ToolkitListScopesParams(TypedDict, total=False):
    auth_scheme: NotRequired[Literal["OAUTH2", "S2S_OAUTH2"]]
    toolkit_version: NotRequired[str]


__all__ = [
    "ToolkitListScopesParams",
]
