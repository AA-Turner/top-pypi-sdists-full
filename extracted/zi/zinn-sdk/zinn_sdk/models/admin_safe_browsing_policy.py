from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_safe_browsing_policy_usage import AdminSafeBrowsingPolicyUsage


T = TypeVar("T", bound="AdminSafeBrowsingPolicy")


@_attrs_define
class AdminSafeBrowsingPolicy:
    """
    Attributes:
        apex_every_minutes (int):
        host_every_hours (int):
        lookup_concurrency (int):
        currency (str):
        price_per_1000_minor (int): Price per 1
        free_calls_per_month (int):
        monthly_budget_minor (int): The cost alert fires when the projected month passes this.
        usage (AdminSafeBrowsingPolicyUsage):
        updated_at (datetime.datetime | Unset):
    """

    apex_every_minutes: int
    host_every_hours: int
    lookup_concurrency: int
    currency: str
    price_per_1000_minor: int
    free_calls_per_month: int
    monthly_budget_minor: int
    usage: AdminSafeBrowsingPolicyUsage
    updated_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        apex_every_minutes = self.apex_every_minutes

        host_every_hours = self.host_every_hours

        lookup_concurrency = self.lookup_concurrency

        currency = self.currency

        price_per_1000_minor = self.price_per_1000_minor

        free_calls_per_month = self.free_calls_per_month

        monthly_budget_minor = self.monthly_budget_minor

        usage = self.usage.to_dict()

        updated_at: str | Unset = UNSET
        if not isinstance(self.updated_at, Unset):
            updated_at = self.updated_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "apex_every_minutes": apex_every_minutes,
                "host_every_hours": host_every_hours,
                "lookup_concurrency": lookup_concurrency,
                "currency": currency,
                "price_per_1000_minor": price_per_1000_minor,
                "free_calls_per_month": free_calls_per_month,
                "monthly_budget_minor": monthly_budget_minor,
                "usage": usage,
            }
        )
        if updated_at is not UNSET:
            field_dict["updated_at"] = updated_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_safe_browsing_policy_usage import AdminSafeBrowsingPolicyUsage  # noqa: PLC0415

        d = dict(src_dict)
        apex_every_minutes = d.pop("apex_every_minutes")

        host_every_hours = d.pop("host_every_hours")

        lookup_concurrency = d.pop("lookup_concurrency")

        currency = d.pop("currency")

        price_per_1000_minor = d.pop("price_per_1000_minor")

        free_calls_per_month = d.pop("free_calls_per_month")

        monthly_budget_minor = d.pop("monthly_budget_minor")

        usage = AdminSafeBrowsingPolicyUsage.from_dict(d.pop("usage"))

        _updated_at = d.pop("updated_at", UNSET)
        updated_at: datetime.datetime | Unset
        if isinstance(_updated_at, Unset):
            updated_at = UNSET
        else:
            updated_at = datetime.datetime.fromisoformat(_updated_at)

        admin_safe_browsing_policy = cls(
            apex_every_minutes=apex_every_minutes,
            host_every_hours=host_every_hours,
            lookup_concurrency=lookup_concurrency,
            currency=currency,
            price_per_1000_minor=price_per_1000_minor,
            free_calls_per_month=free_calls_per_month,
            monthly_budget_minor=monthly_budget_minor,
            usage=usage,
            updated_at=updated_at,
        )

        admin_safe_browsing_policy.additional_properties = d
        return admin_safe_browsing_policy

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
