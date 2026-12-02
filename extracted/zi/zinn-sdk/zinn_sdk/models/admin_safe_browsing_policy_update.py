from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminSafeBrowsingPolicyUpdate")


@_attrs_define
class AdminSafeBrowsingPolicyUpdate:
    """
    Attributes:
        apex_every_minutes (int | Unset):
        host_every_hours (int | Unset):
        lookup_concurrency (int | Unset):
        currency (str | Unset):
        price_per_1000_minor (int | Unset):
        free_calls_per_month (int | Unset):
        monthly_budget_minor (int | Unset):
        note (str | Unset):
    """

    apex_every_minutes: int | Unset = UNSET
    host_every_hours: int | Unset = UNSET
    lookup_concurrency: int | Unset = UNSET
    currency: str | Unset = UNSET
    price_per_1000_minor: int | Unset = UNSET
    free_calls_per_month: int | Unset = UNSET
    monthly_budget_minor: int | Unset = UNSET
    note: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        apex_every_minutes = self.apex_every_minutes

        host_every_hours = self.host_every_hours

        lookup_concurrency = self.lookup_concurrency

        currency = self.currency

        price_per_1000_minor = self.price_per_1000_minor

        free_calls_per_month = self.free_calls_per_month

        monthly_budget_minor = self.monthly_budget_minor

        note = self.note

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if apex_every_minutes is not UNSET:
            field_dict["apex_every_minutes"] = apex_every_minutes
        if host_every_hours is not UNSET:
            field_dict["host_every_hours"] = host_every_hours
        if lookup_concurrency is not UNSET:
            field_dict["lookup_concurrency"] = lookup_concurrency
        if currency is not UNSET:
            field_dict["currency"] = currency
        if price_per_1000_minor is not UNSET:
            field_dict["price_per_1000_minor"] = price_per_1000_minor
        if free_calls_per_month is not UNSET:
            field_dict["free_calls_per_month"] = free_calls_per_month
        if monthly_budget_minor is not UNSET:
            field_dict["monthly_budget_minor"] = monthly_budget_minor
        if note is not UNSET:
            field_dict["note"] = note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        apex_every_minutes = d.pop("apex_every_minutes", UNSET)

        host_every_hours = d.pop("host_every_hours", UNSET)

        lookup_concurrency = d.pop("lookup_concurrency", UNSET)

        currency = d.pop("currency", UNSET)

        price_per_1000_minor = d.pop("price_per_1000_minor", UNSET)

        free_calls_per_month = d.pop("free_calls_per_month", UNSET)

        monthly_budget_minor = d.pop("monthly_budget_minor", UNSET)

        note = d.pop("note", UNSET)

        admin_safe_browsing_policy_update = cls(
            apex_every_minutes=apex_every_minutes,
            host_every_hours=host_every_hours,
            lookup_concurrency=lookup_concurrency,
            currency=currency,
            price_per_1000_minor=price_per_1000_minor,
            free_calls_per_month=free_calls_per_month,
            monthly_budget_minor=monthly_budget_minor,
            note=note,
        )

        admin_safe_browsing_policy_update.additional_properties = d
        return admin_safe_browsing_policy_update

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
