from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="PaymentProviderField")


@_attrs_define
class PaymentProviderField:
    """One value the operator pastes in, described well enough to find it in the provider's own console. The field list is
    data, not layout, so a new provider or a new setting needs no screen change.

        Attributes:
            key (str): The driver's settings key (`api_key`, `webhook_secret`, `client_id`, …). Not a display name — a
                renamed key produces a driver that cannot authenticate.
            label (str): What the provider itself calls it.
            purpose (str): What it is used for.
            where (str): The click path inside the provider's dashboard. Example: Stripe Dashboard → Developers → API keys →
                Secret key → Reveal..
            secret (bool): `true` ⇒ the value is held in Vault and is **never** returned. `value` is then a four-character
                recognition hint, or empty.
            required (bool): Whether the provider is unusable without it.
            example (str): A shape hint for the input. Never a real value.
            value (str): The stored value for a public field; `…` plus the last four characters for a secret; empty when
                nothing is stored.
            configured (bool): Whether anything is stored for this field.
    """

    key: str
    label: str
    purpose: str
    where: str
    secret: bool
    required: bool
    example: str
    value: str
    configured: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        label = self.label

        purpose = self.purpose

        where = self.where

        secret = self.secret

        required = self.required

        example = self.example

        value = self.value

        configured = self.configured

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "label": label,
                "purpose": purpose,
                "where": where,
                "secret": secret,
                "required": required,
                "example": example,
                "value": value,
                "configured": configured,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key")

        label = d.pop("label")

        purpose = d.pop("purpose")

        where = d.pop("where")

        secret = d.pop("secret")

        required = d.pop("required")

        example = d.pop("example")

        value = d.pop("value")

        configured = d.pop("configured")

        payment_provider_field = cls(
            key=key,
            label=label,
            purpose=purpose,
            where=where,
            secret=secret,
            required=required,
            example=example,
            value=value,
            configured=configured,
        )

        payment_provider_field.additional_properties = d
        return payment_provider_field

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
