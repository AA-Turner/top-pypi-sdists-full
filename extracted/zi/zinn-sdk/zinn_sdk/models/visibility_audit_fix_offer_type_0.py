from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.visibility_audit_fix_offer_type_0_code import VisibilityAuditFixOfferType0Code
from ..models.visibility_audit_fix_offer_type_0_currency import VisibilityAuditFixOfferType0Currency

T = TypeVar("T", bound="VisibilityAuditFixOfferType0")


@_attrs_define
class VisibilityAuditFixOfferType0:
    """On-page audits with findings only (PKGC-g, g): the one-off fix pack that covers the issues found (small pack up to
    10 issues, full pack up to 40), or null when nothing was found. Buy it as the extra `code`.

        Attributes:
            path (str): The dashboard page of the fix pack add-on (`/billing/add-ons/<code>`).
            code (VisibilityAuditFixOfferType0Code):
            name (str):
            price_minor (int):
            currency (VisibilityAuditFixOfferType0Currency):
            max_issues (int):
            issues_found (int):
            covers_all (bool):
    """

    path: str
    code: VisibilityAuditFixOfferType0Code
    name: str
    price_minor: int
    currency: VisibilityAuditFixOfferType0Currency
    max_issues: int
    issues_found: int
    covers_all: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        path = self.path

        code = self.code.value

        name = self.name

        price_minor = self.price_minor

        currency = self.currency.value

        max_issues = self.max_issues

        issues_found = self.issues_found

        covers_all = self.covers_all

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "path": path,
                "code": code,
                "name": name,
                "price_minor": price_minor,
                "currency": currency,
                "max_issues": max_issues,
                "issues_found": issues_found,
                "covers_all": covers_all,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        path = d.pop("path")

        code = VisibilityAuditFixOfferType0Code(d.pop("code"))

        name = d.pop("name")

        price_minor = d.pop("price_minor")

        currency = VisibilityAuditFixOfferType0Currency(d.pop("currency"))

        max_issues = d.pop("max_issues")

        issues_found = d.pop("issues_found")

        covers_all = d.pop("covers_all")

        visibility_audit_fix_offer_type_0 = cls(
            path=path,
            code=code,
            name=name,
            price_minor=price_minor,
            currency=currency,
            max_issues=max_issues,
            issues_found=issues_found,
            covers_all=covers_all,
        )

        visibility_audit_fix_offer_type_0.additional_properties = d
        return visibility_audit_fix_offer_type_0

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
