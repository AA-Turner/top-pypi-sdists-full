from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.update_ads_chat_channel_body_alerts_item import UpdateAdsChatChannelBodyAlertsItem
from ..types import UNSET, Unset

T = TypeVar("T", bound="UpdateAdsChatChannelBody")


@_attrs_define
class UpdateAdsChatChannelBody:
    """
    Attributes:
        org_id (UUID | Unset):
        label (str | Unset):
        enabled (bool | Unset):
        alerts (list[UpdateAdsChatChannelBodyAlertsItem] | Unset):
        webhook_url (str | Unset):
    """

    org_id: UUID | Unset = UNSET
    label: str | Unset = UNSET
    enabled: bool | Unset = UNSET
    alerts: list[UpdateAdsChatChannelBodyAlertsItem] | Unset = UNSET
    webhook_url: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        label = self.label

        enabled = self.enabled

        alerts: list[str] | Unset = UNSET
        if not isinstance(self.alerts, Unset):
            alerts = []
            for alerts_item_data in self.alerts:
                alerts_item = alerts_item_data.value
                alerts.append(alerts_item)

        webhook_url = self.webhook_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if label is not UNSET:
            field_dict["label"] = label
        if enabled is not UNSET:
            field_dict["enabled"] = enabled
        if alerts is not UNSET:
            field_dict["alerts"] = alerts
        if webhook_url is not UNSET:
            field_dict["webhook_url"] = webhook_url

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        label = d.pop("label", UNSET)

        enabled = d.pop("enabled", UNSET)

        _alerts = d.pop("alerts", UNSET)
        alerts: list[UpdateAdsChatChannelBodyAlertsItem] | Unset = UNSET
        if _alerts is not UNSET:
            alerts = []
            for alerts_item_data in _alerts:
                alerts_item = UpdateAdsChatChannelBodyAlertsItem(alerts_item_data)

                alerts.append(alerts_item)

        webhook_url = d.pop("webhook_url", UNSET)

        update_ads_chat_channel_body = cls(
            org_id=org_id,
            label=label,
            enabled=enabled,
            alerts=alerts,
            webhook_url=webhook_url,
        )

        update_ads_chat_channel_body.additional_properties = d
        return update_ads_chat_channel_body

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
