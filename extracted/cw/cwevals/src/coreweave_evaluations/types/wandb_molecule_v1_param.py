# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

from typing_extensions import Literal, Required, TypedDict

__all__ = ["WandbMoleculeV1Param"]


class WandbMoleculeV1Param(  # type: ignore[call-arg]
    TypedDict,
    total=False,
    extra_items=object,  # pyright: ignore[reportGeneralTypeIssues]
):
    """A V1 W&B Molecule value in an evaluation input or output field.

    Row comparison across EvaluationVersions matches this value by every property except `uri`. An empty optional property matches a missing one.
    """

    extension_type: Required[Literal["wandb-molecule"]]

    schema_version: Required[Literal[1]]

    sha256: Required[str]

    size: Required[int]

    uri: Required[str]
    """W&B run-file URI or artifact reference.

    SDK artifact references preserve the literal manifest path. Row comparison
    across EvaluationVersions ignores this property.
    """

    wb_media_type: Required[Literal["molecule-file"]]

    caption: str
