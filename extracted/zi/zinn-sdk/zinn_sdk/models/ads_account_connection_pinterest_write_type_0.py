from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsAccountConnectionPinterestWriteType0")


@_attrs_define
class AdsAccountConnectionPinterestWriteType0:
    """PINFULL: on a Pinterest connection, whether its sign-in granted `ads:write` (read from Pinterest's own token answer,
    never typed) so approved changes can be sent, and whether the card offers "Reconnect Pinterest Ads" to add it. On
    Trial access Pinterest lets only the app creator's own account grant it. `null` for every other network.

        Attributes:
            granted (bool):
            needs_reconnect (bool):
    """

    granted: bool
    needs_reconnect: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        granted = self.granted

        needs_reconnect = self.needs_reconnect

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "granted": granted,
                "needs_reconnect": needs_reconnect,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        granted = d.pop("granted")

        needs_reconnect = d.pop("needs_reconnect")

        ads_account_connection_pinterest_write_type_0 = cls(
            granted=granted,
            needs_reconnect=needs_reconnect,
        )

        ads_account_connection_pinterest_write_type_0.additional_properties = d
        return ads_account_connection_pinterest_write_type_0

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
