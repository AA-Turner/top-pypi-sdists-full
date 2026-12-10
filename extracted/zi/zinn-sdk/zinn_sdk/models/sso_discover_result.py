from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SsoDiscoverResult")


@_attrs_define
class SsoDiscoverResult:
    """
    Attributes:
        idp_hint (None | str): The provider alias to pass as `idp`, or null (same shape for every address).
    """

    idp_hint: None | str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        idp_hint: None | str
        idp_hint = self.idp_hint

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "idp_hint": idp_hint,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_idp_hint(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        idp_hint = _parse_idp_hint(d.pop("idp_hint"))

        sso_discover_result = cls(
            idp_hint=idp_hint,
        )

        sso_discover_result.additional_properties = d
        return sso_discover_result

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
