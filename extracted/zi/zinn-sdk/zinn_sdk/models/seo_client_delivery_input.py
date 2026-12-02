from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_client_delivery_input_channel import SeoClientDeliveryInputChannel
from ..types import UNSET, Unset

T = TypeVar("T", bound="SeoClientDeliveryInput")


@_attrs_define
class SeoClientDeliveryInput:
    """
    Attributes:
        channel (SeoClientDeliveryInputChannel):
        note (str | Unset):
    """

    channel: SeoClientDeliveryInputChannel
    note: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        channel = self.channel.value

        note = self.note

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "channel": channel,
            }
        )
        if note is not UNSET:
            field_dict["note"] = note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        channel = SeoClientDeliveryInputChannel(d.pop("channel"))

        note = d.pop("note", UNSET)

        seo_client_delivery_input = cls(
            channel=channel,
            note=note,
        )

        seo_client_delivery_input.additional_properties = d
        return seo_client_delivery_input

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
