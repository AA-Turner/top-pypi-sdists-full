from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsConversionSetupGa4EventsItem")


@_attrs_define
class AdsConversionSetupGa4EventsItem:
    """
    Attributes:
        resource (str):
        event (str):
        name (str):
        property_id (str):
        status (str):
        primary (bool):
        chosen (bool):
        conversions (float):
    """

    resource: str
    event: str
    name: str
    property_id: str
    status: str
    primary: bool
    chosen: bool
    conversions: float
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        resource = self.resource

        event = self.event

        name = self.name

        property_id = self.property_id

        status = self.status

        primary = self.primary

        chosen = self.chosen

        conversions = self.conversions

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "resource": resource,
                "event": event,
                "name": name,
                "property_id": property_id,
                "status": status,
                "primary": primary,
                "chosen": chosen,
                "conversions": conversions,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        resource = d.pop("resource")

        event = d.pop("event")

        name = d.pop("name")

        property_id = d.pop("property_id")

        status = d.pop("status")

        primary = d.pop("primary")

        chosen = d.pop("chosen")

        conversions = d.pop("conversions")

        ads_conversion_setup_ga_4_events_item = cls(
            resource=resource,
            event=event,
            name=name,
            property_id=property_id,
            status=status,
            primary=primary,
            chosen=chosen,
            conversions=conversions,
        )

        ads_conversion_setup_ga_4_events_item.additional_properties = d
        return ads_conversion_setup_ga_4_events_item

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
