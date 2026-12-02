from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ResellerDefaultPackageChoice")


@_attrs_define
class ResellerDefaultPackageChoice:
    """
    Attributes:
        plan_version_id (UUID):
        plan_code (str):
        name (str):
        product_line (str):
        monthly_minor (int): The monthly list price in minor units of `currency`.
        currency (str):
    """

    plan_version_id: UUID
    plan_code: str
    name: str
    product_line: str
    monthly_minor: int
    currency: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        plan_version_id = str(self.plan_version_id)

        plan_code = self.plan_code

        name = self.name

        product_line = self.product_line

        monthly_minor = self.monthly_minor

        currency = self.currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "plan_version_id": plan_version_id,
                "plan_code": plan_code,
                "name": name,
                "product_line": product_line,
                "monthly_minor": monthly_minor,
                "currency": currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        plan_version_id = UUID(d.pop("plan_version_id"))

        plan_code = d.pop("plan_code")

        name = d.pop("name")

        product_line = d.pop("product_line")

        monthly_minor = d.pop("monthly_minor")

        currency = d.pop("currency")

        reseller_default_package_choice = cls(
            plan_version_id=plan_version_id,
            plan_code=plan_code,
            name=name,
            product_line=product_line,
            monthly_minor=monthly_minor,
            currency=currency,
        )

        reseller_default_package_choice.additional_properties = d
        return reseller_default_package_choice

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
