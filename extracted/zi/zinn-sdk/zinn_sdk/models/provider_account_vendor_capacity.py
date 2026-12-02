from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ProviderAccountVendorCapacity")


@_attrs_define
class ProviderAccountVendorCapacity:
    """One vendor's share of one platform pool. Placeable accounts only, matching what the balancer would actually elect —
    a disabled or intake-closed account's unused ceiling is room no placement can reach.

        Attributes:
            category (str):
            vendor (str):
            accounts (int):
            sites (int):
            unbounded (int): How many of this vendor's placeable accounts carry no ceiling. Travels with every row so a
                reader can see WHY `capacity` is absent instead of being handed a blank, and it is the guard on the per-vendor
                headroom alert.
            capacity (int | None | Unset): Total ceiling across this vendor's bounded accounts, or `null` when none of them
                carries one. ⛔ `null`, never `0`: an unknown amount of room and no room are opposite facts, and a console that
                renders them alike sends an operator to buy accounts they do not need, or not to buy the ones they do.
            headroom (int | None | Unset): Sites this vendor can still take, floored at zero per account so one account
                whose cached count has drifted past its ceiling cannot cancel out a neighbour's genuinely free slots. `null`
                under the same condition as `capacity`.
    """

    category: str
    vendor: str
    accounts: int
    sites: int
    unbounded: int
    capacity: int | None | Unset = UNSET
    headroom: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        category = self.category

        vendor = self.vendor

        accounts = self.accounts

        sites = self.sites

        unbounded = self.unbounded

        capacity: int | None | Unset
        if isinstance(self.capacity, Unset):
            capacity = UNSET
        else:
            capacity = self.capacity

        headroom: int | None | Unset
        if isinstance(self.headroom, Unset):
            headroom = UNSET
        else:
            headroom = self.headroom

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "category": category,
                "vendor": vendor,
                "accounts": accounts,
                "sites": sites,
                "unbounded": unbounded,
            }
        )
        if capacity is not UNSET:
            field_dict["capacity"] = capacity
        if headroom is not UNSET:
            field_dict["headroom"] = headroom

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        category = d.pop("category")

        vendor = d.pop("vendor")

        accounts = d.pop("accounts")

        sites = d.pop("sites")

        unbounded = d.pop("unbounded")

        def _parse_capacity(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        capacity = _parse_capacity(d.pop("capacity", UNSET))

        def _parse_headroom(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        headroom = _parse_headroom(d.pop("headroom", UNSET))

        provider_account_vendor_capacity = cls(
            category=category,
            vendor=vendor,
            accounts=accounts,
            sites=sites,
            unbounded=unbounded,
            capacity=capacity,
            headroom=headroom,
        )

        provider_account_vendor_capacity.additional_properties = d
        return provider_account_vendor_capacity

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
