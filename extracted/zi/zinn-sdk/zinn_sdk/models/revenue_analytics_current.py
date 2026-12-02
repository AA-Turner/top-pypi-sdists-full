from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="RevenueAnalyticsCurrent")


@_attrs_define
class RevenueAnalyticsCurrent:
    """
    Attributes:
        key (str):
        name (str):
        mrr_usd_minor (int):
        accounts (int):
        arpa_usd_minor (int):
    """

    key: str
    name: str
    mrr_usd_minor: int
    accounts: int
    arpa_usd_minor: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        name = self.name

        mrr_usd_minor = self.mrr_usd_minor

        accounts = self.accounts

        arpa_usd_minor = self.arpa_usd_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "name": name,
                "mrr_usd_minor": mrr_usd_minor,
                "accounts": accounts,
                "arpa_usd_minor": arpa_usd_minor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key")

        name = d.pop("name")

        mrr_usd_minor = d.pop("mrr_usd_minor")

        accounts = d.pop("accounts")

        arpa_usd_minor = d.pop("arpa_usd_minor")

        revenue_analytics_current = cls(
            key=key,
            name=name,
            mrr_usd_minor=mrr_usd_minor,
            accounts=accounts,
            arpa_usd_minor=arpa_usd_minor,
        )

        revenue_analytics_current.additional_properties = d
        return revenue_analytics_current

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
