from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsOfferProfileEdit")


@_attrs_define
class AdsOfferProfileEdit:
    """OFFERFIT — a customer's own profile of what one campaign sells.

    Attributes:
        sells (list[str]):
        summary (str | Unset):
        not_sells (list[str] | Unset):
        rivals (list[str] | Unset):
    """

    sells: list[str]
    summary: str | Unset = UNSET
    not_sells: list[str] | Unset = UNSET
    rivals: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        sells = self.sells

        summary = self.summary

        not_sells: list[str] | Unset = UNSET
        if not isinstance(self.not_sells, Unset):
            not_sells = self.not_sells

        rivals: list[str] | Unset = UNSET
        if not isinstance(self.rivals, Unset):
            rivals = self.rivals

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "sells": sells,
            }
        )
        if summary is not UNSET:
            field_dict["summary"] = summary
        if not_sells is not UNSET:
            field_dict["not_sells"] = not_sells
        if rivals is not UNSET:
            field_dict["rivals"] = rivals

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        sells = cast(list[str], d.pop("sells"))

        summary = d.pop("summary", UNSET)

        not_sells = cast(list[str], d.pop("not_sells", UNSET))

        rivals = cast(list[str], d.pop("rivals", UNSET))

        ads_offer_profile_edit = cls(
            sells=sells,
            summary=summary,
            not_sells=not_sells,
            rivals=rivals,
        )

        ads_offer_profile_edit.additional_properties = d
        return ads_offer_profile_edit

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
