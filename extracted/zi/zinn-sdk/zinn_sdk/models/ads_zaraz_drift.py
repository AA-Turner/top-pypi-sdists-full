from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_zaraz_drift_state import AdsZarazDriftState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_zaraz_drift_item import AdsZarazDriftItem


T = TypeVar("T", bound="AdsZarazDrift")


@_attrs_define
class AdsZarazDrift:
    """
    Attributes:
        state (AdsZarazDriftState):
        edited (bool | Unset):
        hub_ahead (bool | Unset):
        items (list[AdsZarazDriftItem] | Unset):
        item_count (int | Unset):
        hub_version (int | Unset):
        installed_hub_version (int | Unset):
        checked_at (datetime.datetime | Unset):
        error (str | Unset): The last daily read's refusal code (empty when it worked).
        zone_consent_on (bool | Unset): The zone's Zaraz consent switch as this read or write found it, kept whether or
            not the zone is installed.
    """

    state: AdsZarazDriftState
    edited: bool | Unset = UNSET
    hub_ahead: bool | Unset = UNSET
    items: list[AdsZarazDriftItem] | Unset = UNSET
    item_count: int | Unset = UNSET
    hub_version: int | Unset = UNSET
    installed_hub_version: int | Unset = UNSET
    checked_at: datetime.datetime | Unset = UNSET
    error: str | Unset = UNSET
    zone_consent_on: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        state = self.state.value

        edited = self.edited

        hub_ahead = self.hub_ahead

        items: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.items, Unset):
            items = []
            for items_item_data in self.items:
                items_item = items_item_data.to_dict()
                items.append(items_item)

        item_count = self.item_count

        hub_version = self.hub_version

        installed_hub_version = self.installed_hub_version

        checked_at: str | Unset = UNSET
        if not isinstance(self.checked_at, Unset):
            checked_at = self.checked_at.isoformat()

        error = self.error

        zone_consent_on = self.zone_consent_on

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "state": state,
            }
        )
        if edited is not UNSET:
            field_dict["edited"] = edited
        if hub_ahead is not UNSET:
            field_dict["hub_ahead"] = hub_ahead
        if items is not UNSET:
            field_dict["items"] = items
        if item_count is not UNSET:
            field_dict["item_count"] = item_count
        if hub_version is not UNSET:
            field_dict["hub_version"] = hub_version
        if installed_hub_version is not UNSET:
            field_dict["installed_hub_version"] = installed_hub_version
        if checked_at is not UNSET:
            field_dict["checked_at"] = checked_at
        if error is not UNSET:
            field_dict["error"] = error
        if zone_consent_on is not UNSET:
            field_dict["zone_consent_on"] = zone_consent_on

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_zaraz_drift_item import AdsZarazDriftItem  # noqa: PLC0415

        d = dict(src_dict)
        state = AdsZarazDriftState(d.pop("state"))

        edited = d.pop("edited", UNSET)

        hub_ahead = d.pop("hub_ahead", UNSET)

        _items = d.pop("items", UNSET)
        items: list[AdsZarazDriftItem] | Unset = UNSET
        if _items is not UNSET:
            items = []
            for items_item_data in _items:
                items_item = AdsZarazDriftItem.from_dict(items_item_data)

                items.append(items_item)

        item_count = d.pop("item_count", UNSET)

        hub_version = d.pop("hub_version", UNSET)

        installed_hub_version = d.pop("installed_hub_version", UNSET)

        _checked_at = d.pop("checked_at", UNSET)
        checked_at: datetime.datetime | Unset
        if isinstance(_checked_at, Unset):
            checked_at = UNSET
        else:
            checked_at = datetime.datetime.fromisoformat(_checked_at)

        error = d.pop("error", UNSET)

        zone_consent_on = d.pop("zone_consent_on", UNSET)

        ads_zaraz_drift = cls(
            state=state,
            edited=edited,
            hub_ahead=hub_ahead,
            items=items,
            item_count=item_count,
            hub_version=hub_version,
            installed_hub_version=installed_hub_version,
            checked_at=checked_at,
            error=error,
            zone_consent_on=zone_consent_on,
        )

        ads_zaraz_drift.additional_properties = d
        return ads_zaraz_drift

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
