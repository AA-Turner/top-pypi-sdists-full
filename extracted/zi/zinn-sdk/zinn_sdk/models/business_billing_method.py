from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="BusinessBillingMethod")


@_attrs_define
class BusinessBillingMethod:
    """**How many plans bill to what method** (owner, 2026-08-24). One bucket per `(gateway, method_type, currency)`, read
    from each organisation's PRIMARY mandate — which is what the next charge would actually land on. Includes a bucket
    with an empty `gateway` for organisations holding NO stored method: those subscriptions cannot be collected by any
    means, and dropping them would make the distribution silently add up to less than the estate.

        Attributes:
            gateway (str): `stripe` | `paypal` | `nowpayments`, or empty when the org has no stored mandate.
            method_type (str): The gateway's own name for the instrument — `card`, `sepa_debit`, `paypal`, or empty.
            label (str):
            currency (str):
            can_auto_rebill (bool): Whether this instrument may be charged off-session (`billing.mandate_capability`).
            orgs (int):
            subscriptions (int): Live paying subscriptions that would bill to it. **This is "how many plans".**
            mrr_minor (int):
            by_line (list[list[Any]]): `[line_code, subscriptions, mrr_minor]` — the same split, per product line.
    """

    gateway: str
    method_type: str
    label: str
    currency: str
    can_auto_rebill: bool
    orgs: int
    subscriptions: int
    mrr_minor: int
    by_line: list[list[Any]]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        gateway = self.gateway

        method_type = self.method_type

        label = self.label

        currency = self.currency

        can_auto_rebill = self.can_auto_rebill

        orgs = self.orgs

        subscriptions = self.subscriptions

        mrr_minor = self.mrr_minor

        by_line = []
        for by_line_item_data in self.by_line:
            by_line_item = by_line_item_data

            by_line.append(by_line_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "gateway": gateway,
                "method_type": method_type,
                "label": label,
                "currency": currency,
                "can_auto_rebill": can_auto_rebill,
                "orgs": orgs,
                "subscriptions": subscriptions,
                "mrr_minor": mrr_minor,
                "by_line": by_line,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        gateway = d.pop("gateway")

        method_type = d.pop("method_type")

        label = d.pop("label")

        currency = d.pop("currency")

        can_auto_rebill = d.pop("can_auto_rebill")

        orgs = d.pop("orgs")

        subscriptions = d.pop("subscriptions")

        mrr_minor = d.pop("mrr_minor")

        by_line = []
        _by_line = d.pop("by_line")
        for by_line_item_data in _by_line:
            by_line_item = cast(list[Any], by_line_item_data)

            by_line.append(by_line_item)

        business_billing_method = cls(
            gateway=gateway,
            method_type=method_type,
            label=label,
            currency=currency,
            can_auto_rebill=can_auto_rebill,
            orgs=orgs,
            subscriptions=subscriptions,
            mrr_minor=mrr_minor,
            by_line=by_line,
        )

        business_billing_method.additional_properties = d
        return business_billing_method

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
