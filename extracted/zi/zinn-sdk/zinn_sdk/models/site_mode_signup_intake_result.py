from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_mode_signup_intake_result_code import SiteModeSignupIntakeResultCode
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteModeSignupIntakeResult")


@_attrs_define
class SiteModeSignupIntakeResult:
    """
    Attributes:
        accepted (bool | Unset):
        code (SiteModeSignupIntakeResultCode | Unset):
    """

    accepted: bool | Unset = UNSET
    code: SiteModeSignupIntakeResultCode | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        accepted = self.accepted

        code: str | Unset = UNSET
        if not isinstance(self.code, Unset):
            code = self.code.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if accepted is not UNSET:
            field_dict["accepted"] = accepted
        if code is not UNSET:
            field_dict["code"] = code

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        accepted = d.pop("accepted", UNSET)

        _code = d.pop("code", UNSET)
        code: SiteModeSignupIntakeResultCode | Unset
        if isinstance(_code, Unset):
            code = UNSET
        else:
            code = SiteModeSignupIntakeResultCode(_code)

        site_mode_signup_intake_result = cls(
            accepted=accepted,
            code=code,
        )

        site_mode_signup_intake_result.additional_properties = d
        return site_mode_signup_intake_result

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
