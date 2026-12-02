from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsSiteGuardMonitor")


@_attrs_define
class AdsSiteGuardMonitor:
    """One of the org's own uptime monitors (za-N1).

    Attributes:
        id (UUID):
        url (str):
        label (str):
        state (str): `unknown` · `up` · `down` (the monitor's own state).
    """

    id: UUID
    url: str
    label: str
    state: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        url = self.url

        label = self.label

        state = self.state

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "url": url,
                "label": label,
                "state": state,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        url = d.pop("url")

        label = d.pop("label")

        state = d.pop("state")

        ads_site_guard_monitor = cls(
            id=id,
            url=url,
            label=label,
            state=state,
        )

        ads_site_guard_monitor.additional_properties = d
        return ads_site_guard_monitor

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
