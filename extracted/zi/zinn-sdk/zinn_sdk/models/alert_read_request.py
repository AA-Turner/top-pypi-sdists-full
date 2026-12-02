from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AlertReadRequest")


@_attrs_define
class AlertReadRequest:
    """
    Attributes:
        alert_keys (list[str]): The keys the panel actually rendered. ⛔ A list, never a "mark everything" boolean: an
            alert that arrived between the render and the click must NOT be marked seen, and a server-side "all" would do
            exactly that. "Mark all read" is this same call with every key on screen.
    """

    alert_keys: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        alert_keys = self.alert_keys

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "alert_keys": alert_keys,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        alert_keys = cast(list[str], d.pop("alert_keys"))

        alert_read_request = cls(
            alert_keys=alert_keys,
        )

        alert_read_request.additional_properties = d
        return alert_read_request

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
