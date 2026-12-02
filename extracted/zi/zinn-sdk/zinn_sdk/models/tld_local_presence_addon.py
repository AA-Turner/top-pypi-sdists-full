from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.money_amount import MoneyAmount


T = TypeVar("T", bound="TldLocalPresenceAddon")


@_attrs_define
class TldLocalPresenceAddon:
    """
    Attributes:
        company_only (bool): The registry's trustee serves only a company owner, never a person.
        per_year (MoneyAmount): A money value — integer minor units + an ISO 4217 code (CLAUDE.md §2.8).
    """

    company_only: bool
    per_year: MoneyAmount
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        company_only = self.company_only

        per_year = self.per_year.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "company_only": company_only,
                "per_year": per_year,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.money_amount import MoneyAmount  # noqa: PLC0415

        d = dict(src_dict)
        company_only = d.pop("company_only")

        per_year = MoneyAmount.from_dict(d.pop("per_year"))

        tld_local_presence_addon = cls(
            company_only=company_only,
            per_year=per_year,
        )

        tld_local_presence_addon.additional_properties = d
        return tld_local_presence_addon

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
