# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

from typing import Iterable
from typing_extensions import Literal, Required, TypedDict

from .wandb_image_v1_param import WandbImageV1Param

__all__ = ["WandbImageListV1Param"]


class WandbImageListV1Param(  # type: ignore[call-arg]
    TypedDict,
    total=False,
    extra_items=object,  # pyright: ignore[reportGeneralTypeIssues]
):
    """
    An ordered list of up to 128 V1 W&B images in an evaluation input or output field. Its compact JSON encoding must be smaller than 3,500,000 UTF-8 bytes. Order and duplicates participate in row comparison. Additional properties also participate in row comparison.
    """

    extension_type: Required[Literal["wandb-image-list"]]

    items: Required[Iterable[WandbImageV1Param]]
    """Images in order, including duplicates.

    An empty list differs from a null cell. Row comparison uses each image's V1
    identity, excluding image and overlay file URIs.
    """

    schema_version: Required[Literal[1]]
