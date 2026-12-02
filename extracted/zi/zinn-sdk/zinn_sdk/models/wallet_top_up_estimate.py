from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="WalletTopUpEstimate")


@_attrs_define
class WalletTopUpEstimate:
    """What a proposed top-up will actually credit — the disclosure shown **before** the customer pays.

    Attributes:
        currency (str):
        gateway (str):
        quoted_minor (int): What the customer asked to add.
        expected_credit_minor (int): What we expect to put in their balance.
        is_estimate (bool): ⛔ **Not decoration.** `true` only on a rail whose credit could still move after the customer
            paid in full. While the top-up fee is absorbed (owner 2026-11-21) no rail has that property, so this is `false`
            everywhere; a client must still read it before rendering `expected_credit_minor` as a promise.
        refundable (bool): ⚖️ Always `false` for Zinn® credit. *"credit is not returnable ever, even on account closure
            etc."* — owner, 2026-08-22. Returned at the point of sale because that is where a non-refundable purchase must
            be disclosed.
        expires (bool): ⚖️ Always `false`. Credit never expires — the deliberate other half of never refundable: *"you
            cannot have it back"* is only defensible alongside *"and you never lose it"*.
    """

    currency: str
    gateway: str
    quoted_minor: int
    expected_credit_minor: int
    is_estimate: bool
    refundable: bool
    expires: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        currency = self.currency

        gateway = self.gateway

        quoted_minor = self.quoted_minor

        expected_credit_minor = self.expected_credit_minor

        is_estimate = self.is_estimate

        refundable = self.refundable

        expires = self.expires

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "currency": currency,
                "gateway": gateway,
                "quoted_minor": quoted_minor,
                "expected_credit_minor": expected_credit_minor,
                "is_estimate": is_estimate,
                "refundable": refundable,
                "expires": expires,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        currency = d.pop("currency")

        gateway = d.pop("gateway")

        quoted_minor = d.pop("quoted_minor")

        expected_credit_minor = d.pop("expected_credit_minor")

        is_estimate = d.pop("is_estimate")

        refundable = d.pop("refundable")

        expires = d.pop("expires")

        wallet_top_up_estimate = cls(
            currency=currency,
            gateway=gateway,
            quoted_minor=quoted_minor,
            expected_credit_minor=expected_credit_minor,
            is_estimate=is_estimate,
            refundable=refundable,
            expires=expires,
        )

        wallet_top_up_estimate.additional_properties = d
        return wallet_top_up_estimate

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
