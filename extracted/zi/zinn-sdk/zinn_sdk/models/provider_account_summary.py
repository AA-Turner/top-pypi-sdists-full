from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.provider_account_vendor_capacity import ProviderAccountVendorCapacity


T = TypeVar("T", bound="ProviderAccountSummary")


@_attrs_define
class ProviderAccountSummary:
    """Whole-pool counts, sent on the FIRST page only. Not derivable client-side: a filter over the loaded rows is a claim
    about the whole pool made from one page.

        Attributes:
            total (int):
            healthy (int):
            degraded (int):
            dead (int):
            unknown (int):
            disabled (int):
            at_capacity (int): Accounts sitting at their ceiling. A number, not a banner: one full account in a pool of
                forty is normal operation and reads as a hint to add more.
            empty_pools (list[str]): Categories whose platform pool has nothing placeable left.
            pools_at_capacity (list[str]): Categories where usable accounts exist and **every one** is at its ceiling. A
                different condition from `empty_pools` with a different fix — add an account *or* raise a ceiling — and the two
                are mutually exclusive by construction.
            vendor_capacity (list[ProviderAccountVendorCapacity]): Capacity per VENDOR within each platform pool. A
                different question from `at_capacity`, which counts individual accounts at their ceiling: this says how much
                room a whole vendor has left, and it is the only granularity at which the question is answerable. A vendor that
                publishes no per-account limit contributes an unknown amount of room, so a category total mixes a known ceiling
                with an unknown one and means nothing — on this estate the `cdn` pool's entire headroom belongs to one vendor
                while 202 accounts of another have no stated limit at all.
    """

    total: int
    healthy: int
    degraded: int
    dead: int
    unknown: int
    disabled: int
    at_capacity: int
    empty_pools: list[str]
    pools_at_capacity: list[str]
    vendor_capacity: list[ProviderAccountVendorCapacity]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        total = self.total

        healthy = self.healthy

        degraded = self.degraded

        dead = self.dead

        unknown = self.unknown

        disabled = self.disabled

        at_capacity = self.at_capacity

        empty_pools = self.empty_pools

        pools_at_capacity = self.pools_at_capacity

        vendor_capacity = []
        for vendor_capacity_item_data in self.vendor_capacity:
            vendor_capacity_item = vendor_capacity_item_data.to_dict()
            vendor_capacity.append(vendor_capacity_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "total": total,
                "healthy": healthy,
                "degraded": degraded,
                "dead": dead,
                "unknown": unknown,
                "disabled": disabled,
                "at_capacity": at_capacity,
                "empty_pools": empty_pools,
                "pools_at_capacity": pools_at_capacity,
                "vendor_capacity": vendor_capacity,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.provider_account_vendor_capacity import ProviderAccountVendorCapacity  # noqa: PLC0415

        d = dict(src_dict)
        total = d.pop("total")

        healthy = d.pop("healthy")

        degraded = d.pop("degraded")

        dead = d.pop("dead")

        unknown = d.pop("unknown")

        disabled = d.pop("disabled")

        at_capacity = d.pop("at_capacity")

        empty_pools = cast(list[str], d.pop("empty_pools"))

        pools_at_capacity = cast(list[str], d.pop("pools_at_capacity"))

        vendor_capacity = []
        _vendor_capacity = d.pop("vendor_capacity")
        for vendor_capacity_item_data in _vendor_capacity:
            vendor_capacity_item = ProviderAccountVendorCapacity.from_dict(vendor_capacity_item_data)

            vendor_capacity.append(vendor_capacity_item)

        provider_account_summary = cls(
            total=total,
            healthy=healthy,
            degraded=degraded,
            dead=dead,
            unknown=unknown,
            disabled=disabled,
            at_capacity=at_capacity,
            empty_pools=empty_pools,
            pools_at_capacity=pools_at_capacity,
            vendor_capacity=vendor_capacity,
        )

        provider_account_summary.additional_properties = d
        return provider_account_summary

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
