from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="XeroAppLimits")


@_attrs_define
class XeroAppLimits:
    """
    Attributes:
        connection_limit (int | Unset): Organizations our Xero plan allows. The free Starter tier is 5; moving up is a
            tier change at developer.xero.com.
        alert_at (int | Unset): Warn when this many slots are in use. ⛔ Must not exceed `connectionLimit` — an alert
            above the cap could never fire.
        alert_enabled (bool | Unset): Whether to warn about approaching the cap. ⛔ A real switch, for the unlimited end
            state. Turning it off does not silence the separate alert for customers actually being refused.
        notes (str | Unset): Which plan this reflects and when it was bought.
    """

    connection_limit: int | Unset = UNSET
    alert_at: int | Unset = UNSET
    alert_enabled: bool | Unset = UNSET
    notes: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connection_limit = self.connection_limit

        alert_at = self.alert_at

        alert_enabled = self.alert_enabled

        notes = self.notes

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if connection_limit is not UNSET:
            field_dict["connectionLimit"] = connection_limit
        if alert_at is not UNSET:
            field_dict["alertAt"] = alert_at
        if alert_enabled is not UNSET:
            field_dict["alertEnabled"] = alert_enabled
        if notes is not UNSET:
            field_dict["notes"] = notes

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        connection_limit = d.pop("connectionLimit", UNSET)

        alert_at = d.pop("alertAt", UNSET)

        alert_enabled = d.pop("alertEnabled", UNSET)

        notes = d.pop("notes", UNSET)

        xero_app_limits = cls(
            connection_limit=connection_limit,
            alert_at=alert_at,
            alert_enabled=alert_enabled,
            notes=notes,
        )

        xero_app_limits.additional_properties = d
        return xero_app_limits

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
