from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.business_manual_renewal_cause import BusinessManualRenewalCause

T = TypeVar("T", bound="BusinessManualRenewal")


@_attrs_define
class BusinessManualRenewal:
    """Customers who cannot be auto-renewed, split by CAUSE so each half has a remedy. Three genuinely different situations
    that a single count would blur.

        Attributes:
            cause (BusinessManualRenewalCause): `market` — a `BillingMarketRule` forbids an off-session charge here; nothing
                is wrong with the customer or their card, and asking them for a different one would change nothing. `instrument`
                — they stored something we cannot reuse. `none` — no stored mandate at all, which is the urgent one: their
                orders land in `pending_payment` and stay there.
            country (str):
            detail (str):
            orgs (int):
            subscriptions (int):
            mrr_minor (int):
    """

    cause: BusinessManualRenewalCause
    country: str
    detail: str
    orgs: int
    subscriptions: int
    mrr_minor: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        cause = self.cause.value

        country = self.country

        detail = self.detail

        orgs = self.orgs

        subscriptions = self.subscriptions

        mrr_minor = self.mrr_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "cause": cause,
                "country": country,
                "detail": detail,
                "orgs": orgs,
                "subscriptions": subscriptions,
                "mrr_minor": mrr_minor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        cause = BusinessManualRenewalCause(d.pop("cause"))

        country = d.pop("country")

        detail = d.pop("detail")

        orgs = d.pop("orgs")

        subscriptions = d.pop("subscriptions")

        mrr_minor = d.pop("mrr_minor")

        business_manual_renewal = cls(
            cause=cause,
            country=country,
            detail=detail,
            orgs=orgs,
            subscriptions=subscriptions,
            mrr_minor=mrr_minor,
        )

        business_manual_renewal.additional_properties = d
        return business_manual_renewal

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
