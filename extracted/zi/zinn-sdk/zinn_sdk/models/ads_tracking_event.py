from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_tracking_event_kind import AdsTrackingEventKind
from ..models.ads_tracking_event_source import AdsTrackingEventSource

if TYPE_CHECKING:
    from ..models.ads_tracking_event_network import AdsTrackingEventNetwork


T = TypeVar("T", bound="AdsTrackingEvent")


@_attrs_define
class AdsTrackingEvent:
    """
    Attributes:
        kind (AdsTrackingEventKind):
        external_ref (str): The order / trial id in YOUR system.
        occurred_at (datetime.datetime):
        source (AdsTrackingEventSource):
        value_minor (int | None): Integer minor units of `currency`.
        currency (str):
        networks (list[AdsTrackingEventNetwork]):
    """

    kind: AdsTrackingEventKind
    external_ref: str
    occurred_at: datetime.datetime
    source: AdsTrackingEventSource
    value_minor: int | None
    currency: str
    networks: list[AdsTrackingEventNetwork]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        external_ref = self.external_ref

        occurred_at = self.occurred_at.isoformat()

        source = self.source.value

        value_minor: int | None
        value_minor = self.value_minor

        currency = self.currency

        networks = []
        for networks_item_data in self.networks:
            networks_item = networks_item_data.to_dict()
            networks.append(networks_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "external_ref": external_ref,
                "occurred_at": occurred_at,
                "source": source,
                "value_minor": value_minor,
                "currency": currency,
                "networks": networks,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_tracking_event_network import AdsTrackingEventNetwork  # noqa: PLC0415

        d = dict(src_dict)
        kind = AdsTrackingEventKind(d.pop("kind"))

        external_ref = d.pop("external_ref")

        occurred_at = datetime.datetime.fromisoformat(d.pop("occurred_at"))

        source = AdsTrackingEventSource(d.pop("source"))

        def _parse_value_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        value_minor = _parse_value_minor(d.pop("value_minor"))

        currency = d.pop("currency")

        networks = []
        _networks = d.pop("networks")
        for networks_item_data in _networks:
            networks_item = AdsTrackingEventNetwork.from_dict(networks_item_data)

            networks.append(networks_item)

        ads_tracking_event = cls(
            kind=kind,
            external_ref=external_ref,
            occurred_at=occurred_at,
            source=source,
            value_minor=value_minor,
            currency=currency,
            networks=networks,
        )

        ads_tracking_event.additional_properties = d
        return ads_tracking_event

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
