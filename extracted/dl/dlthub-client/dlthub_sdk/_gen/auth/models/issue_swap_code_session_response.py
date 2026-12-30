from __future__ import annotations

# Python internals
from collections.abc import Mapping
from typing import Any, Self, TypeVar

# Other libraries
from attrs import define as _attrs_define, field as _attrs_field

T = TypeVar("T", bound="IssueSwapCodeSessionResponse")


@_attrs_define
class IssueSwapCodeSessionResponse:
    """
    Attributes:
        expires_in (int):
        swap_code (str):
    """

    expires_in: int
    swap_code: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        expires_in = self.expires_in

        swap_code = self.swap_code

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "expires_in": expires_in,
                "swap_code": swap_code,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        d = dict(src_dict)
        expires_in = d.pop("expires_in")

        swap_code = d.pop("swap_code")

        issue_swap_code_session_response = cls(
            expires_in=expires_in,
            swap_code=swap_code,
        )

        issue_swap_code_session_response.additional_properties = d
        return issue_swap_code_session_response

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
