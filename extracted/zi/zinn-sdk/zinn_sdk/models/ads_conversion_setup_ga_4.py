from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_conversion_setup_ga_4_state import AdsConversionSetupGa4State
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_conversion_setup_ga_4_events_item import AdsConversionSetupGa4EventsItem
    from ..models.ads_conversion_setup_ga_4_properties_item import AdsConversionSetupGa4PropertiesItem


T = TypeVar("T", bound="AdsConversionSetupGa4")


@_attrs_define
class AdsConversionSetupGa4:
    """Google only; empty on Microsoft.

    Attributes:
        state (AdsConversionSetupGa4State | Unset):
        properties (list[AdsConversionSetupGa4PropertiesItem] | Unset):
        events (list[AdsConversionSetupGa4EventsItem] | Unset):
    """

    state: AdsConversionSetupGa4State | Unset = UNSET
    properties: list[AdsConversionSetupGa4PropertiesItem] | Unset = UNSET
    events: list[AdsConversionSetupGa4EventsItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        state: str | Unset = UNSET
        if not isinstance(self.state, Unset):
            state = self.state.value

        properties: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.properties, Unset):
            properties = []
            for properties_item_data in self.properties:
                properties_item = properties_item_data.to_dict()
                properties.append(properties_item)

        events: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.events, Unset):
            events = []
            for events_item_data in self.events:
                events_item = events_item_data.to_dict()
                events.append(events_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if state is not UNSET:
            field_dict["state"] = state
        if properties is not UNSET:
            field_dict["properties"] = properties
        if events is not UNSET:
            field_dict["events"] = events

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_conversion_setup_ga_4_events_item import AdsConversionSetupGa4EventsItem  # noqa: PLC0415
        from ..models.ads_conversion_setup_ga_4_properties_item import AdsConversionSetupGa4PropertiesItem  # noqa: PLC0415

        d = dict(src_dict)
        _state = d.pop("state", UNSET)
        state: AdsConversionSetupGa4State | Unset
        if isinstance(_state, Unset):
            state = UNSET
        else:
            state = AdsConversionSetupGa4State(_state)

        _properties = d.pop("properties", UNSET)
        properties: list[AdsConversionSetupGa4PropertiesItem] | Unset = UNSET
        if _properties is not UNSET:
            properties = []
            for properties_item_data in _properties:
                properties_item = AdsConversionSetupGa4PropertiesItem.from_dict(properties_item_data)

                properties.append(properties_item)

        _events = d.pop("events", UNSET)
        events: list[AdsConversionSetupGa4EventsItem] | Unset = UNSET
        if _events is not UNSET:
            events = []
            for events_item_data in _events:
                events_item = AdsConversionSetupGa4EventsItem.from_dict(events_item_data)

                events.append(events_item)

        ads_conversion_setup_ga_4 = cls(
            state=state,
            properties=properties,
            events=events,
        )

        ads_conversion_setup_ga_4.additional_properties = d
        return ads_conversion_setup_ga_4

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
