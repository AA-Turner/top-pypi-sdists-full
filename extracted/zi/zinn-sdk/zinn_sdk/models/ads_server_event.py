from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_server_event_click_ids_item import AdsServerEventClickIdsItem

if TYPE_CHECKING:
    from ..models.ads_server_event_delivery import AdsServerEventDelivery


T = TypeVar("T", bound="AdsServerEvent")


@_attrs_define
class AdsServerEvent:
    """
    Attributes:
        event_id (str):
        kind (str):
        occurred_at (datetime.datetime):
        received_at (datetime.datetime):
        value_minor (int | None):
        currency (str):
        has_email_hash (bool):
        click_ids (list[AdsServerEventClickIdsItem]): Which click ids it carried (never their values).
        consent (str):
        fanned_out_at (datetime.datetime | None):
        deliveries (list[AdsServerEventDelivery]):
    """

    event_id: str
    kind: str
    occurred_at: datetime.datetime
    received_at: datetime.datetime
    value_minor: int | None
    currency: str
    has_email_hash: bool
    click_ids: list[AdsServerEventClickIdsItem]
    consent: str
    fanned_out_at: datetime.datetime | None
    deliveries: list[AdsServerEventDelivery]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        event_id = self.event_id

        kind = self.kind

        occurred_at = self.occurred_at.isoformat()

        received_at = self.received_at.isoformat()

        value_minor: int | None
        value_minor = self.value_minor

        currency = self.currency

        has_email_hash = self.has_email_hash

        click_ids = []
        for click_ids_item_data in self.click_ids:
            click_ids_item = click_ids_item_data.value
            click_ids.append(click_ids_item)

        consent = self.consent

        fanned_out_at: None | str
        if isinstance(self.fanned_out_at, datetime.datetime):
            fanned_out_at = self.fanned_out_at.isoformat()
        else:
            fanned_out_at = self.fanned_out_at

        deliveries = []
        for deliveries_item_data in self.deliveries:
            deliveries_item = deliveries_item_data.to_dict()
            deliveries.append(deliveries_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "event_id": event_id,
                "kind": kind,
                "occurred_at": occurred_at,
                "received_at": received_at,
                "value_minor": value_minor,
                "currency": currency,
                "has_email_hash": has_email_hash,
                "click_ids": click_ids,
                "consent": consent,
                "fanned_out_at": fanned_out_at,
                "deliveries": deliveries,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_server_event_delivery import AdsServerEventDelivery  # noqa: PLC0415

        d = dict(src_dict)
        event_id = d.pop("event_id")

        kind = d.pop("kind")

        occurred_at = datetime.datetime.fromisoformat(d.pop("occurred_at"))

        received_at = datetime.datetime.fromisoformat(d.pop("received_at"))

        def _parse_value_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        value_minor = _parse_value_minor(d.pop("value_minor"))

        currency = d.pop("currency")

        has_email_hash = d.pop("has_email_hash")

        click_ids = []
        _click_ids = d.pop("click_ids")
        for click_ids_item_data in _click_ids:
            click_ids_item = AdsServerEventClickIdsItem(click_ids_item_data)

            click_ids.append(click_ids_item)

        consent = d.pop("consent")

        def _parse_fanned_out_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                fanned_out_at_type_0 = datetime.datetime.fromisoformat(data)

                return fanned_out_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        fanned_out_at = _parse_fanned_out_at(d.pop("fanned_out_at"))

        deliveries = []
        _deliveries = d.pop("deliveries")
        for deliveries_item_data in _deliveries:
            deliveries_item = AdsServerEventDelivery.from_dict(deliveries_item_data)

            deliveries.append(deliveries_item)

        ads_server_event = cls(
            event_id=event_id,
            kind=kind,
            occurred_at=occurred_at,
            received_at=received_at,
            value_minor=value_minor,
            currency=currency,
            has_email_hash=has_email_hash,
            click_ids=click_ids,
            consent=consent,
            fanned_out_at=fanned_out_at,
            deliveries=deliveries,
        )

        ads_server_event.additional_properties = d
        return ads_server_event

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
