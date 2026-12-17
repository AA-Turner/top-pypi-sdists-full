from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="PartnerSiteFixRunRequestCurrentAdditionalProperty")


@_attrs_define
class PartnerSiteFixRunRequestCurrentAdditionalProperty:
    """
    Attributes:
        exists (bool):
        content (str | Unset):
    """

    exists: bool
    content: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        exists = self.exists

        content = self.content

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "exists": exists,
            }
        )
        if content is not UNSET:
            field_dict["content"] = content

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        exists = d.pop("exists")

        content = d.pop("content", UNSET)

        partner_site_fix_run_request_current_additional_property = cls(
            exists=exists,
            content=content,
        )

        return partner_site_fix_run_request_current_additional_property
