from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsAccountConnectionVendorGrants")


@_attrs_define
class AdsAccountConnectionVendorGrants:
    """TTFULL: what this connection's grant may do, MEASURED from the network's own answers (never typed). TikTok keys:
    `writes` (campaign, ad group, ad and negative keyword changes), `audiences` (audience exclusions), `diagnosis`
    (TikTok's own ad group diagnosis). A key that is absent was never measured (the daily audit measures it); `false`
    means the network refused it for this grant. Empty for a network that does not measure its grant.

    """

    additional_properties: dict[str, bool] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ads_account_connection_vendor_grants = cls()

        ads_account_connection_vendor_grants.additional_properties = d
        return ads_account_connection_vendor_grants

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> bool:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: bool) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
