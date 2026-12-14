from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PartnerSeoAutopilotOrderCreateTarget")


@_attrs_define
class PartnerSeoAutopilotOrderCreateTarget:
    """Required for a link placement; the page on the brand's site it points at.

    Attributes:
        url (str | Unset):
        anchor_text (str | Unset):
    """

    url: str | Unset = UNSET
    anchor_text: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        url = self.url

        anchor_text = self.anchor_text

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if url is not UNSET:
            field_dict["url"] = url
        if anchor_text is not UNSET:
            field_dict["anchor_text"] = anchor_text

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        url = d.pop("url", UNSET)

        anchor_text = d.pop("anchor_text", UNSET)

        partner_seo_autopilot_order_create_target = cls(
            url=url,
            anchor_text=anchor_text,
        )

        partner_seo_autopilot_order_create_target.additional_properties = d
        return partner_seo_autopilot_order_create_target

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
