from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="CarryMarketplaceVendorIdentityCheckResponse200")


@_attrs_define
class CarryMarketplaceVendorIdentityCheckResponse200:
    """
    Attributes:
        carried (bool):
        code (None | str): Why it was not carried: not_found, lookup_failed, not_verified, name_mismatch, too_old,
            document_expired, not_document_selfie, already_used; null when carried.
        state (str):
    """

    carried: bool
    code: None | str
    state: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        carried = self.carried

        code: None | str
        code = self.code

        state = self.state

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "carried": carried,
                "code": code,
                "state": state,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        carried = d.pop("carried")

        def _parse_code(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        code = _parse_code(d.pop("code"))

        state = d.pop("state")

        carry_marketplace_vendor_identity_check_response_200 = cls(
            carried=carried,
            code=code,
            state=state,
        )

        carry_marketplace_vendor_identity_check_response_200.additional_properties = d
        return carry_marketplace_vendor_identity_check_response_200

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
