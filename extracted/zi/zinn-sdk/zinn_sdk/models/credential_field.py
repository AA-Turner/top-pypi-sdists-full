from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="CredentialField")


@_attrs_define
class CredentialField:
    """
    Attributes:
        key (str): The driver setting name, which is also the key it is stored under. Form, bundle and driver share one
            vocabulary, so there is no translation table to get wrong.
        secret (bool): Whether to mask the input and treat it as write-only. ⛔ Account identifiers (`subscription_id`,
            `resource_group`) are deliberately **not** secret — masking them means a customer cannot check the field they
            are most likely to mistype.
    """

    key: str
    secret: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        secret = self.secret

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "secret": secret,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key")

        secret = d.pop("secret")

        credential_field = cls(
            key=key,
            secret=secret,
        )

        credential_field.additional_properties = d
        return credential_field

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
