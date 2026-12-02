from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="UpdateAdsCallNumberBody")


@_attrs_define
class UpdateAdsCallNumberBody:
    """
    Attributes:
        forward_to (str | Unset): The US phone number (E.164) calls are forwarded to; `""` switches forwarding off — the
            number is kept and every call to it is refused unanswered (no minute is billed). One of our own tracking numbers
            is refused (`callForwardToNotOffered`).
        name (str | Unset):
    """

    forward_to: str | Unset = UNSET
    name: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        forward_to = self.forward_to

        name = self.name

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if forward_to is not UNSET:
            field_dict["forward_to"] = forward_to
        if name is not UNSET:
            field_dict["name"] = name

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        forward_to = d.pop("forward_to", UNSET)

        name = d.pop("name", UNSET)

        update_ads_call_number_body = cls(
            forward_to=forward_to,
            name=name,
        )

        update_ads_call_number_body.additional_properties = d
        return update_ads_call_number_body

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
