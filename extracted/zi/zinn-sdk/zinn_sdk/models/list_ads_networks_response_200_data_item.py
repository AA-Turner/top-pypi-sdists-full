from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.list_ads_networks_response_200_data_item_capabilities_item import (
    ListAdsNetworksResponse200DataItemCapabilitiesItem,
)

T = TypeVar("T", bound="ListAdsNetworksResponse200DataItem")


@_attrs_define
class ListAdsNetworksResponse200DataItem:
    """
    Attributes:
        platform (str):
        label (str):
        click_id (str):
        capabilities (list[ListAdsNetworksResponse200DataItemCapabilitiesItem]):
        campaign_feed (bool):
        audit (bool):
        conversion_upload (bool): ZA320-FU2: conversion tracking UPLOADS to this network (missed-conversion recovery,
            upload actions, profit values, CRM / checkout / product sources).
        truth_check (bool): ZA320-FU2: the tracking truth check reads what this network credited (ChatGPT Ads: read
            only, no upload).
        writes (bool): ADSINTRO r2: Zinn® Ads sends changes to this network (approve-first, 30-day undo). `false` =
            reports only: its driver refuses every write and the audit proposes nothing there.
        available (bool):
        status_url (str): The network's own status board (the §2.57 vendor registry), `""` when it publishes none. The
            Connect screen links it when a sign-in failed with `why=provider_outage` (CBRETRY).
    """

    platform: str
    label: str
    click_id: str
    capabilities: list[ListAdsNetworksResponse200DataItemCapabilitiesItem]
    campaign_feed: bool
    audit: bool
    conversion_upload: bool
    truth_check: bool
    writes: bool
    available: bool
    status_url: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        platform = self.platform

        label = self.label

        click_id = self.click_id

        capabilities = []
        for capabilities_item_data in self.capabilities:
            capabilities_item = capabilities_item_data.value
            capabilities.append(capabilities_item)

        campaign_feed = self.campaign_feed

        audit = self.audit

        conversion_upload = self.conversion_upload

        truth_check = self.truth_check

        writes = self.writes

        available = self.available

        status_url = self.status_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "platform": platform,
                "label": label,
                "click_id": click_id,
                "capabilities": capabilities,
                "campaign_feed": campaign_feed,
                "audit": audit,
                "conversion_upload": conversion_upload,
                "truth_check": truth_check,
                "writes": writes,
                "available": available,
                "status_url": status_url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        platform = d.pop("platform")

        label = d.pop("label")

        click_id = d.pop("click_id")

        capabilities = []
        _capabilities = d.pop("capabilities")
        for capabilities_item_data in _capabilities:
            capabilities_item = ListAdsNetworksResponse200DataItemCapabilitiesItem(capabilities_item_data)

            capabilities.append(capabilities_item)

        campaign_feed = d.pop("campaign_feed")

        audit = d.pop("audit")

        conversion_upload = d.pop("conversion_upload")

        truth_check = d.pop("truth_check")

        writes = d.pop("writes")

        available = d.pop("available")

        status_url = d.pop("status_url")

        list_ads_networks_response_200_data_item = cls(
            platform=platform,
            label=label,
            click_id=click_id,
            capabilities=capabilities,
            campaign_feed=campaign_feed,
            audit=audit,
            conversion_upload=conversion_upload,
            truth_check=truth_check,
            writes=writes,
            available=available,
            status_url=status_url,
        )

        list_ads_networks_response_200_data_item.additional_properties = d
        return list_ads_networks_response_200_data_item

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
