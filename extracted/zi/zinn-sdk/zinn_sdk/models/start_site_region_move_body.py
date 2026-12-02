from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="StartSiteRegionMoveBody")


@_attrs_define
class StartSiteRegionMoveBody:
    """
    Attributes:
        region (str): A city code from `regions`.
        currency (str | Unset): The fee's currency (defaults to the account's).
        gateway (str | Unset): The payment rail for a paid move (optional).
    """

    region: str
    currency: str | Unset = UNSET
    gateway: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        region = self.region

        currency = self.currency

        gateway = self.gateway

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "region": region,
            }
        )
        if currency is not UNSET:
            field_dict["currency"] = currency
        if gateway is not UNSET:
            field_dict["gateway"] = gateway

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        region = d.pop("region")

        currency = d.pop("currency", UNSET)

        gateway = d.pop("gateway", UNSET)

        start_site_region_move_body = cls(
            region=region,
            currency=currency,
            gateway=gateway,
        )

        start_site_region_move_body.additional_properties = d
        return start_site_region_move_body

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
