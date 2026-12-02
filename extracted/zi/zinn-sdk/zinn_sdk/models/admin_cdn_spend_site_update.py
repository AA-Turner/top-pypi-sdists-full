from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminCdnSpendSiteUpdate")


@_attrs_define
class AdminCdnSpendSiteUpdate:
    """
    Attributes:
        cap_override_micros (int | None | Unset):
        enforce_override (bool | None | Unset):
        note (str | Unset):
    """

    cap_override_micros: int | None | Unset = UNSET
    enforce_override: bool | None | Unset = UNSET
    note: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        cap_override_micros: int | None | Unset
        if isinstance(self.cap_override_micros, Unset):
            cap_override_micros = UNSET
        else:
            cap_override_micros = self.cap_override_micros

        enforce_override: bool | None | Unset
        if isinstance(self.enforce_override, Unset):
            enforce_override = UNSET
        else:
            enforce_override = self.enforce_override

        note = self.note

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if cap_override_micros is not UNSET:
            field_dict["cap_override_micros"] = cap_override_micros
        if enforce_override is not UNSET:
            field_dict["enforce_override"] = enforce_override
        if note is not UNSET:
            field_dict["note"] = note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_cap_override_micros(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        cap_override_micros = _parse_cap_override_micros(d.pop("cap_override_micros", UNSET))

        def _parse_enforce_override(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        enforce_override = _parse_enforce_override(d.pop("enforce_override", UNSET))

        note = d.pop("note", UNSET)

        admin_cdn_spend_site_update = cls(
            cap_override_micros=cap_override_micros,
            enforce_override=enforce_override,
            note=note,
        )

        admin_cdn_spend_site_update.additional_properties = d
        return admin_cdn_spend_site_update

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
