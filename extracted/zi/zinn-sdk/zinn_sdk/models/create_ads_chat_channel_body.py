from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.create_ads_chat_channel_body_alerts_item import CreateAdsChatChannelBodyAlertsItem
from ..models.create_ads_chat_channel_body_kind import CreateAdsChatChannelBodyKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="CreateAdsChatChannelBody")


@_attrs_define
class CreateAdsChatChannelBody:
    """
    Attributes:
        kind (CreateAdsChatChannelBodyKind):
        webhook_url (str):
        org_id (UUID | Unset):
        label (str | Unset):
        alerts (list[CreateAdsChatChannelBodyAlertsItem] | Unset): Defaults to all three.
    """

    kind: CreateAdsChatChannelBodyKind
    webhook_url: str
    org_id: UUID | Unset = UNSET
    label: str | Unset = UNSET
    alerts: list[CreateAdsChatChannelBodyAlertsItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        webhook_url = self.webhook_url

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        label = self.label

        alerts: list[str] | Unset = UNSET
        if not isinstance(self.alerts, Unset):
            alerts = []
            for alerts_item_data in self.alerts:
                alerts_item = alerts_item_data.value
                alerts.append(alerts_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "webhook_url": webhook_url,
            }
        )
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if label is not UNSET:
            field_dict["label"] = label
        if alerts is not UNSET:
            field_dict["alerts"] = alerts

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = CreateAdsChatChannelBodyKind(d.pop("kind"))

        webhook_url = d.pop("webhook_url")

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        label = d.pop("label", UNSET)

        _alerts = d.pop("alerts", UNSET)
        alerts: list[CreateAdsChatChannelBodyAlertsItem] | Unset = UNSET
        if _alerts is not UNSET:
            alerts = []
            for alerts_item_data in _alerts:
                alerts_item = CreateAdsChatChannelBodyAlertsItem(alerts_item_data)

                alerts.append(alerts_item)

        create_ads_chat_channel_body = cls(
            kind=kind,
            webhook_url=webhook_url,
            org_id=org_id,
            label=label,
            alerts=alerts,
        )

        create_ads_chat_channel_body.additional_properties = d
        return create_ads_chat_channel_body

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
