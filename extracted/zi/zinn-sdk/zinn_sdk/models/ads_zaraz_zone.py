from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsZarazZone")


@_attrs_define
class AdsZarazZone:
    """One Cloudflare zone a Zaraz token reaches (za-131).

    Attributes:
        zone_id (str):
        zone_name (str):
        status (str): Cloudflare's zone status (active, pending, …).
        account_id (str):
        account_name (str):
    """

    zone_id: str
    zone_name: str
    status: str
    account_id: str
    account_name: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        zone_id = self.zone_id

        zone_name = self.zone_name

        status = self.status

        account_id = self.account_id

        account_name = self.account_name

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "zone_id": zone_id,
                "zone_name": zone_name,
                "status": status,
                "account_id": account_id,
                "account_name": account_name,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        zone_id = d.pop("zone_id")

        zone_name = d.pop("zone_name")

        status = d.pop("status")

        account_id = d.pop("account_id")

        account_name = d.pop("account_name")

        ads_zaraz_zone = cls(
            zone_id=zone_id,
            zone_name=zone_name,
            status=status,
            account_id=account_id,
            account_name=account_name,
        )

        ads_zaraz_zone.additional_properties = d
        return ads_zaraz_zone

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
