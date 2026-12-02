from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_cdn_spend_event import AdminCdnSpendEvent
    from ..models.admin_cdn_spend_policy import AdminCdnSpendPolicy
    from ..models.admin_cdn_spend_site import AdminCdnSpendSite
    from ..models.admin_cdn_spend_tier import AdminCdnSpendTier
    from ..models.admin_cdn_spend_vendor import AdminCdnSpendVendor


T = TypeVar("T", bound="AdminCdnSpendEnvelopeData")


@_attrs_define
class AdminCdnSpendEnvelopeData:
    """
    Attributes:
        policy (AdminCdnSpendPolicy):
        protected_org_ids (list[UUID]):
        vendors (list[AdminCdnSpendVendor]):
        tiers (list[AdminCdnSpendTier]):
        sites (list[AdminCdnSpendSite]):
        total_sites (int):
        paused_sites (int):
        events (list[AdminCdnSpendEvent]):
        fallback_sites (int | Unset): DAY-0816: Premium CDN sites on the free CDN until their overage is paid.
    """

    policy: AdminCdnSpendPolicy
    protected_org_ids: list[UUID]
    vendors: list[AdminCdnSpendVendor]
    tiers: list[AdminCdnSpendTier]
    sites: list[AdminCdnSpendSite]
    total_sites: int
    paused_sites: int
    events: list[AdminCdnSpendEvent]
    fallback_sites: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        policy = self.policy.to_dict()

        protected_org_ids = []
        for protected_org_ids_item_data in self.protected_org_ids:
            protected_org_ids_item = str(protected_org_ids_item_data)
            protected_org_ids.append(protected_org_ids_item)

        vendors = []
        for vendors_item_data in self.vendors:
            vendors_item = vendors_item_data.to_dict()
            vendors.append(vendors_item)

        tiers = []
        for tiers_item_data in self.tiers:
            tiers_item = tiers_item_data.to_dict()
            tiers.append(tiers_item)

        sites = []
        for sites_item_data in self.sites:
            sites_item = sites_item_data.to_dict()
            sites.append(sites_item)

        total_sites = self.total_sites

        paused_sites = self.paused_sites

        events = []
        for events_item_data in self.events:
            events_item = events_item_data.to_dict()
            events.append(events_item)

        fallback_sites = self.fallback_sites

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "policy": policy,
                "protected_org_ids": protected_org_ids,
                "vendors": vendors,
                "tiers": tiers,
                "sites": sites,
                "total_sites": total_sites,
                "paused_sites": paused_sites,
                "events": events,
            }
        )
        if fallback_sites is not UNSET:
            field_dict["fallback_sites"] = fallback_sites

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_cdn_spend_event import AdminCdnSpendEvent  # noqa: PLC0415
        from ..models.admin_cdn_spend_policy import AdminCdnSpendPolicy  # noqa: PLC0415
        from ..models.admin_cdn_spend_site import AdminCdnSpendSite  # noqa: PLC0415
        from ..models.admin_cdn_spend_tier import AdminCdnSpendTier  # noqa: PLC0415
        from ..models.admin_cdn_spend_vendor import AdminCdnSpendVendor  # noqa: PLC0415

        d = dict(src_dict)
        policy = AdminCdnSpendPolicy.from_dict(d.pop("policy"))

        protected_org_ids = []
        _protected_org_ids = d.pop("protected_org_ids")
        for protected_org_ids_item_data in _protected_org_ids:
            protected_org_ids_item = UUID(protected_org_ids_item_data)

            protected_org_ids.append(protected_org_ids_item)

        vendors = []
        _vendors = d.pop("vendors")
        for vendors_item_data in _vendors:
            vendors_item = AdminCdnSpendVendor.from_dict(vendors_item_data)

            vendors.append(vendors_item)

        tiers = []
        _tiers = d.pop("tiers")
        for tiers_item_data in _tiers:
            tiers_item = AdminCdnSpendTier.from_dict(tiers_item_data)

            tiers.append(tiers_item)

        sites = []
        _sites = d.pop("sites")
        for sites_item_data in _sites:
            sites_item = AdminCdnSpendSite.from_dict(sites_item_data)

            sites.append(sites_item)

        total_sites = d.pop("total_sites")

        paused_sites = d.pop("paused_sites")

        events = []
        _events = d.pop("events")
        for events_item_data in _events:
            events_item = AdminCdnSpendEvent.from_dict(events_item_data)

            events.append(events_item)

        fallback_sites = d.pop("fallback_sites", UNSET)

        admin_cdn_spend_envelope_data = cls(
            policy=policy,
            protected_org_ids=protected_org_ids,
            vendors=vendors,
            tiers=tiers,
            sites=sites,
            total_sites=total_sites,
            paused_sites=paused_sites,
            events=events,
            fallback_sites=fallback_sites,
        )

        admin_cdn_spend_envelope_data.additional_properties = d
        return admin_cdn_spend_envelope_data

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
