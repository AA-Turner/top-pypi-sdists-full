from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsOfferProfile")


@_attrs_define
class AdsOfferProfile:
    """OFFERFIT — the automatic profile the audit read for one campaign.

    Attributes:
        summary (str):
        sells (list[str]):
        not_sells (list[str]):
        rivals (list[str]):
        edited (bool):
    """

    summary: str
    sells: list[str]
    not_sells: list[str]
    rivals: list[str]
    edited: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        summary = self.summary

        sells = self.sells

        not_sells = self.not_sells

        rivals = self.rivals

        edited = self.edited

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "summary": summary,
                "sells": sells,
                "not_sells": not_sells,
                "rivals": rivals,
                "edited": edited,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        summary = d.pop("summary")

        sells = cast(list[str], d.pop("sells"))

        not_sells = cast(list[str], d.pop("not_sells"))

        rivals = cast(list[str], d.pop("rivals"))

        edited = d.pop("edited")

        ads_offer_profile = cls(
            summary=summary,
            sells=sells,
            not_sells=not_sells,
            rivals=rivals,
            edited=edited,
        )

        ads_offer_profile.additional_properties = d
        return ads_offer_profile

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
