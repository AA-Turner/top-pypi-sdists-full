from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="PublicCheckoutRequestSignInLanding")


@_attrs_define
class PublicCheckoutRequestSignInLanding:
    """P1-040. Where a FREE order's one-use sign-in link (`sign_in_url`) lands: the app trial landing's own query. Only
    `trial`, `plan`, `stack`, `promo` and `pw` with short code values (`[A-Za-z0-9._:-]{1,64}`) are kept, appended to
    the fixed `/order/complete?order=…` path; anything else is dropped. Ignored on a paid order.

    """

    additional_properties: dict[str, str] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        public_checkout_request_sign_in_landing = cls()

        public_checkout_request_sign_in_landing.additional_properties = d
        return public_checkout_request_sign_in_landing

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
