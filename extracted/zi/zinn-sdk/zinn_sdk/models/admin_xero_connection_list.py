from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_xero_connection import AdminXeroConnection


T = TypeVar("T", bound="AdminXeroConnectionList")


@_attrs_define
class AdminXeroConnectionList:
    """
    Attributes:
        items (list[AdminXeroConnection]):
        total (int):
        slots_used (int): Organization slots in use — `connected` PLUS `needs_reconnect`. ⛔ Not the number of healthy
            connections: a dead token still holds its slot at Xero.
        slots_max (int): The application's ceiling, read from the constant the engine refuses on. A vendor limit, not a
            plan.
        slots_free (int):
        alert_at (int | Unset): The slots-in-use figure the operator asked to be warned at.
        alert_enabled (bool | Unset):
        notes (str | Unset):
    """

    items: list[AdminXeroConnection]
    total: int
    slots_used: int
    slots_max: int
    slots_free: int
    alert_at: int | Unset = UNSET
    alert_enabled: bool | Unset = UNSET
    notes: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        total = self.total

        slots_used = self.slots_used

        slots_max = self.slots_max

        slots_free = self.slots_free

        alert_at = self.alert_at

        alert_enabled = self.alert_enabled

        notes = self.notes

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "items": items,
                "total": total,
                "slotsUsed": slots_used,
                "slotsMax": slots_max,
                "slotsFree": slots_free,
            }
        )
        if alert_at is not UNSET:
            field_dict["alertAt"] = alert_at
        if alert_enabled is not UNSET:
            field_dict["alertEnabled"] = alert_enabled
        if notes is not UNSET:
            field_dict["notes"] = notes

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_xero_connection import AdminXeroConnection  # noqa: PLC0415

        d = dict(src_dict)
        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = AdminXeroConnection.from_dict(items_item_data)

            items.append(items_item)

        total = d.pop("total")

        slots_used = d.pop("slotsUsed")

        slots_max = d.pop("slotsMax")

        slots_free = d.pop("slotsFree")

        alert_at = d.pop("alertAt", UNSET)

        alert_enabled = d.pop("alertEnabled", UNSET)

        notes = d.pop("notes", UNSET)

        admin_xero_connection_list = cls(
            items=items,
            total=total,
            slots_used=slots_used,
            slots_max=slots_max,
            slots_free=slots_free,
            alert_at=alert_at,
            alert_enabled=alert_enabled,
            notes=notes,
        )

        admin_xero_connection_list.additional_properties = d
        return admin_xero_connection_list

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
