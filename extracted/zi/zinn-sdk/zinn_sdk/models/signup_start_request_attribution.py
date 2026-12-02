from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SignupStartRequestAttribution")


@_attrs_define
class SignupStartRequestAttribution:
    """Where the visitor came from, as the sign-up page's browser captured it (the `touch` shape of `/v1/me/acquisition-
    touch`, same kept keys; others are dropped). Kept on the sign-up so that when the confirm link is opened in another
    browser, which can only report Direct, the account still records this source (ATTRIB-R1, docs/750 §2).

    """

    additional_properties: dict[str, str] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        signup_start_request_attribution = cls()

        signup_start_request_attribution.additional_properties = d
        return signup_start_request_attribution

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> str:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: str) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
