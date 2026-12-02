from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_signal_values_settings_signals_item_kind import AdsSignalValuesSettingsSignalsItemKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsSignalValuesSettingsSignalsItem")


@_attrs_define
class AdsSignalValuesSettingsSignalsItem:
    """
    Attributes:
        kind (AdsSignalValuesSettingsSignalsItemKind):
        auto (bool | Unset):
        override_minor (int | None | Unset):
        action (str | Unset):
    """

    kind: AdsSignalValuesSettingsSignalsItemKind
    auto: bool | Unset = UNSET
    override_minor: int | None | Unset = UNSET
    action: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        auto = self.auto

        override_minor: int | None | Unset
        if isinstance(self.override_minor, Unset):
            override_minor = UNSET
        else:
            override_minor = self.override_minor

        action = self.action

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
            }
        )
        if auto is not UNSET:
            field_dict["auto"] = auto
        if override_minor is not UNSET:
            field_dict["override_minor"] = override_minor
        if action is not UNSET:
            field_dict["action"] = action

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = AdsSignalValuesSettingsSignalsItemKind(d.pop("kind"))

        auto = d.pop("auto", UNSET)

        def _parse_override_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        override_minor = _parse_override_minor(d.pop("override_minor", UNSET))

        action = d.pop("action", UNSET)

        ads_signal_values_settings_signals_item = cls(
            kind=kind,
            auto=auto,
            override_minor=override_minor,
            action=action,
        )

        ads_signal_values_settings_signals_item.additional_properties = d
        return ads_signal_values_settings_signals_item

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
