from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsTrackingCheckByProviderItem")


@_attrs_define
class AdsTrackingCheckByProviderItem:
    """
    Attributes:
        provider (str):
        checkout (bool): True for a checkout provider.
        real (int):
        matchable (int):
        uploaded (int):
        lost (int):
        lost_pct (int):
    """

    provider: str
    checkout: bool
    real: int
    matchable: int
    uploaded: int
    lost: int
    lost_pct: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        provider = self.provider

        checkout = self.checkout

        real = self.real

        matchable = self.matchable

        uploaded = self.uploaded

        lost = self.lost

        lost_pct = self.lost_pct

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "provider": provider,
                "checkout": checkout,
                "real": real,
                "matchable": matchable,
                "uploaded": uploaded,
                "lost": lost,
                "lost_pct": lost_pct,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        provider = d.pop("provider")

        checkout = d.pop("checkout")

        real = d.pop("real")

        matchable = d.pop("matchable")

        uploaded = d.pop("uploaded")

        lost = d.pop("lost")

        lost_pct = d.pop("lost_pct")

        ads_tracking_check_by_provider_item = cls(
            provider=provider,
            checkout=checkout,
            real=real,
            matchable=matchable,
            uploaded=uploaded,
            lost=lost,
            lost_pct=lost_pct,
        )

        ads_tracking_check_by_provider_item.additional_properties = d
        return ads_tracking_check_by_provider_item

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
