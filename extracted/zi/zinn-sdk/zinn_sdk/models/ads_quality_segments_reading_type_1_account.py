from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsQualitySegmentsReadingType1Account")


@_attrs_define
class AdsQualitySegmentsReadingType1Account:
    """
    Attributes:
        signups (float | Unset):
        activated (float | Unset):
        paid (float | Unset):
        activation_rate (float | Unset):
    """

    signups: float | Unset = UNSET
    activated: float | Unset = UNSET
    paid: float | Unset = UNSET
    activation_rate: float | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        signups = self.signups

        activated = self.activated

        paid = self.paid

        activation_rate = self.activation_rate

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if signups is not UNSET:
            field_dict["signups"] = signups
        if activated is not UNSET:
            field_dict["activated"] = activated
        if paid is not UNSET:
            field_dict["paid"] = paid
        if activation_rate is not UNSET:
            field_dict["activation_rate"] = activation_rate

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        signups = d.pop("signups", UNSET)

        activated = d.pop("activated", UNSET)

        paid = d.pop("paid", UNSET)

        activation_rate = d.pop("activation_rate", UNSET)

        ads_quality_segments_reading_type_1_account = cls(
            signups=signups,
            activated=activated,
            paid=paid,
            activation_rate=activation_rate,
        )

        ads_quality_segments_reading_type_1_account.additional_properties = d
        return ads_quality_segments_reading_type_1_account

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
