from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_cdn_spend_vendor_budget_derived_type_0 import AdminCdnSpendVendorBudgetDerivedType0


T = TypeVar("T", bound="AdminCdnSpendVendor")


@_attrs_define
class AdminCdnSpendVendor:
    """
    Attributes:
        vendor (str):
        enforce (bool):
        account_budget_micros (int):
        account_warn_pct (int):
        budget_basis (str):
        updated_by (str):
        updated_at (datetime.datetime | None):
        budget_derived (AdminCdnSpendVendorBudgetDerivedType0 | None | Unset): DAY-0881: the numbers in a basis the
            monthly re-derivation wrote (`max($5, ceil5(1.5 x last month's V2 spend))`), so the console can say it as a
            sentence; null for a staff-typed or seeded basis.
    """

    vendor: str
    enforce: bool
    account_budget_micros: int
    account_warn_pct: int
    budget_basis: str
    updated_by: str
    updated_at: datetime.datetime | None
    budget_derived: AdminCdnSpendVendorBudgetDerivedType0 | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.admin_cdn_spend_vendor_budget_derived_type_0 import AdminCdnSpendVendorBudgetDerivedType0  # noqa: PLC0415

        vendor = self.vendor

        enforce = self.enforce

        account_budget_micros = self.account_budget_micros

        account_warn_pct = self.account_warn_pct

        budget_basis = self.budget_basis

        updated_by = self.updated_by

        updated_at: None | str
        if isinstance(self.updated_at, datetime.datetime):
            updated_at = self.updated_at.isoformat()
        else:
            updated_at = self.updated_at

        budget_derived: dict[str, Any] | None | Unset
        if isinstance(self.budget_derived, Unset):
            budget_derived = UNSET
        elif isinstance(self.budget_derived, AdminCdnSpendVendorBudgetDerivedType0):
            budget_derived = self.budget_derived.to_dict()
        else:
            budget_derived = self.budget_derived

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "vendor": vendor,
                "enforce": enforce,
                "account_budget_micros": account_budget_micros,
                "account_warn_pct": account_warn_pct,
                "budget_basis": budget_basis,
                "updated_by": updated_by,
                "updated_at": updated_at,
            }
        )
        if budget_derived is not UNSET:
            field_dict["budget_derived"] = budget_derived

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_cdn_spend_vendor_budget_derived_type_0 import AdminCdnSpendVendorBudgetDerivedType0  # noqa: PLC0415

        d = dict(src_dict)
        vendor = d.pop("vendor")

        enforce = d.pop("enforce")

        account_budget_micros = d.pop("account_budget_micros")

        account_warn_pct = d.pop("account_warn_pct")

        budget_basis = d.pop("budget_basis")

        updated_by = d.pop("updated_by")

        def _parse_updated_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                updated_at_type_0 = datetime.datetime.fromisoformat(data)

                return updated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        updated_at = _parse_updated_at(d.pop("updated_at"))

        def _parse_budget_derived(data: object) -> AdminCdnSpendVendorBudgetDerivedType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                budget_derived_type_0 = AdminCdnSpendVendorBudgetDerivedType0.from_dict(data)

                return budget_derived_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdminCdnSpendVendorBudgetDerivedType0 | None | Unset, data)

        budget_derived = _parse_budget_derived(d.pop("budget_derived", UNSET))

        admin_cdn_spend_vendor = cls(
            vendor=vendor,
            enforce=enforce,
            account_budget_micros=account_budget_micros,
            account_warn_pct=account_warn_pct,
            budget_basis=budget_basis,
            updated_by=updated_by,
            updated_at=updated_at,
            budget_derived=budget_derived,
        )

        admin_cdn_spend_vendor.additional_properties = d
        return admin_cdn_spend_vendor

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
