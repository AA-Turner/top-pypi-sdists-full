from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AiCreditSettingsWrite")


@_attrs_define
class AiCreditSettingsWrite:
    """
    Attributes:
        auto_topup_enabled (bool):
        auto_topup_pack_code (str | Unset):  Default: ''.
        auto_topup_threshold_micros (int | Unset): `0` keeps the shared low-balance threshold. Any other value below
            `min_threshold_micros` is a `422` — but **only when `auto_topup_enabled` is true**: refusing to let somebody
            switch the feature OFF because a value stored before that floor existed is now too low would be a trap, not a
            guard. Default: 0.
        auto_topup_monthly_cap_micros (int | Unset): `0` uses the computed default. A ceiling smaller than one top-up is
            a `422`: it is not a strict setting, it is an off switch wearing one — every attempt would exceed it and nothing
            would ever be bought. Default: 0.
    """

    auto_topup_enabled: bool
    auto_topup_pack_code: str | Unset = ""
    auto_topup_threshold_micros: int | Unset = 0
    auto_topup_monthly_cap_micros: int | Unset = 0
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        auto_topup_enabled = self.auto_topup_enabled

        auto_topup_pack_code = self.auto_topup_pack_code

        auto_topup_threshold_micros = self.auto_topup_threshold_micros

        auto_topup_monthly_cap_micros = self.auto_topup_monthly_cap_micros

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "auto_topup_enabled": auto_topup_enabled,
            }
        )
        if auto_topup_pack_code is not UNSET:
            field_dict["auto_topup_pack_code"] = auto_topup_pack_code
        if auto_topup_threshold_micros is not UNSET:
            field_dict["auto_topup_threshold_micros"] = auto_topup_threshold_micros
        if auto_topup_monthly_cap_micros is not UNSET:
            field_dict["auto_topup_monthly_cap_micros"] = auto_topup_monthly_cap_micros

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        auto_topup_enabled = d.pop("auto_topup_enabled")

        auto_topup_pack_code = d.pop("auto_topup_pack_code", UNSET)

        auto_topup_threshold_micros = d.pop("auto_topup_threshold_micros", UNSET)

        auto_topup_monthly_cap_micros = d.pop("auto_topup_monthly_cap_micros", UNSET)

        ai_credit_settings_write = cls(
            auto_topup_enabled=auto_topup_enabled,
            auto_topup_pack_code=auto_topup_pack_code,
            auto_topup_threshold_micros=auto_topup_threshold_micros,
            auto_topup_monthly_cap_micros=auto_topup_monthly_cap_micros,
        )

        ai_credit_settings_write.additional_properties = d
        return ai_credit_settings_write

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
