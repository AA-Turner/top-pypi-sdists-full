from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminCdnSpendVendorUpdate")


@_attrs_define
class AdminCdnSpendVendorUpdate:
    """
    Attributes:
        enforce (bool | Unset):
        account_budget_micros (int | Unset):
        account_warn_pct (int | Unset):
        budget_basis (str | Unset):
        note (str | Unset):
    """

    enforce: bool | Unset = UNSET
    account_budget_micros: int | Unset = UNSET
    account_warn_pct: int | Unset = UNSET
    budget_basis: str | Unset = UNSET
    note: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enforce = self.enforce

        account_budget_micros = self.account_budget_micros

        account_warn_pct = self.account_warn_pct

        budget_basis = self.budget_basis

        note = self.note

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if enforce is not UNSET:
            field_dict["enforce"] = enforce
        if account_budget_micros is not UNSET:
            field_dict["account_budget_micros"] = account_budget_micros
        if account_warn_pct is not UNSET:
            field_dict["account_warn_pct"] = account_warn_pct
        if budget_basis is not UNSET:
            field_dict["budget_basis"] = budget_basis
        if note is not UNSET:
            field_dict["note"] = note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enforce = d.pop("enforce", UNSET)

        account_budget_micros = d.pop("account_budget_micros", UNSET)

        account_warn_pct = d.pop("account_warn_pct", UNSET)

        budget_basis = d.pop("budget_basis", UNSET)

        note = d.pop("note", UNSET)

        admin_cdn_spend_vendor_update = cls(
            enforce=enforce,
            account_budget_micros=account_budget_micros,
            account_warn_pct=account_warn_pct,
            budget_basis=budget_basis,
            note=note,
        )

        admin_cdn_spend_vendor_update.additional_properties = d
        return admin_cdn_spend_vendor_update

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
