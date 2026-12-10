from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PostLeadStoreShareOutboundBodyRowsItemStepsItem")


@_attrs_define
class PostLeadStoreShareOutboundBodyRowsItemStepsItem:
    """
    Attributes:
        day (int):
        text (str): Plain-text part, at most 50,000 bytes.
        subject (str | Unset): Required on step 1; a later step without one is sent as `Re:` step 1.
        html (str | Unset): Optional HTML part, at most 100,000 bytes; links https, mailto or cid only.
    """

    day: int
    text: str
    subject: str | Unset = UNSET
    html: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        day = self.day

        text = self.text

        subject = self.subject

        html = self.html

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "day": day,
                "text": text,
            }
        )
        if subject is not UNSET:
            field_dict["subject"] = subject
        if html is not UNSET:
            field_dict["html"] = html

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        day = d.pop("day")

        text = d.pop("text")

        subject = d.pop("subject", UNSET)

        html = d.pop("html", UNSET)

        post_lead_store_share_outbound_body_rows_item_steps_item = cls(
            day=day,
            text=text,
            subject=subject,
            html=html,
        )

        post_lead_store_share_outbound_body_rows_item_steps_item.additional_properties = d
        return post_lead_store_share_outbound_body_rows_item_steps_item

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
