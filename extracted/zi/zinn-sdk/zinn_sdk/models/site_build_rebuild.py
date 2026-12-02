from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteBuildRebuild")


@_attrs_define
class SiteBuildRebuild:
    """
    Attributes:
        brief (str | Unset): The tweaked description. Omit to rebuild from the brief already stored. An empty string is
            refused rather than treated as "no brief".
        provider (str | Unset):
        model (str | Unset):
    """

    brief: str | Unset = UNSET
    provider: str | Unset = UNSET
    model: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        brief = self.brief

        provider = self.provider

        model = self.model

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if brief is not UNSET:
            field_dict["brief"] = brief
        if provider is not UNSET:
            field_dict["provider"] = provider
        if model is not UNSET:
            field_dict["model"] = model

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        brief = d.pop("brief", UNSET)

        provider = d.pop("provider", UNSET)

        model = d.pop("model", UNSET)

        site_build_rebuild = cls(
            brief=brief,
            provider=provider,
            model=model,
        )

        return site_build_rebuild
