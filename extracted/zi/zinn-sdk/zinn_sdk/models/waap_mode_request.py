from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.waap_mode_request_mode import WaapModeRequestMode

T = TypeVar("T", bound="WaapModeRequest")


@_attrs_define
class WaapModeRequest:
    """
    Attributes:
        mode (WaapModeRequestMode): ⛔ `locked` is absent on purpose: it is a state the provider assigns, never one that
            can be requested, and the API answers `422` for it.
    """

    mode: WaapModeRequestMode
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        mode = self.mode.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "mode": mode,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        mode = WaapModeRequestMode(d.pop("mode"))

        waap_mode_request = cls(
            mode=mode,
        )

        waap_mode_request.additional_properties = d
        return waap_mode_request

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
