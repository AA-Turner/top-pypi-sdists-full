from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.get_deploy_button_response_400_code import GetDeployButtonResponse400Code
from ..types import UNSET, Unset

T = TypeVar("T", bound="GetDeployButtonResponse400")


@_attrs_define
class GetDeployButtonResponse400:
    """
    Attributes:
        detail (str | Unset):
        code (GetDeployButtonResponse400Code | Unset):
    """

    detail: str | Unset = UNSET
    code: GetDeployButtonResponse400Code | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        detail = self.detail

        code: str | Unset = UNSET
        if not isinstance(self.code, Unset):
            code = self.code.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if detail is not UNSET:
            field_dict["detail"] = detail
        if code is not UNSET:
            field_dict["code"] = code

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        detail = d.pop("detail", UNSET)

        _code = d.pop("code", UNSET)
        code: GetDeployButtonResponse400Code | Unset
        if isinstance(_code, Unset):
            code = UNSET
        else:
            code = GetDeployButtonResponse400Code(_code)

        get_deploy_button_response_400 = cls(
            detail=detail,
            code=code,
        )

        get_deploy_button_response_400.additional_properties = d
        return get_deploy_button_response_400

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
