from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ResellerServicePackageChange")


@_attrs_define
class ResellerServicePackageChange:
    """
    Attributes:
        plan_code (str): The plan to move onto, by **code**. The newest active version of it is always what gets
            applied, so a plan we have re-priced since your product was configured cannot be sold at its old price.
    """

    plan_code: str

    def to_dict(self) -> dict[str, Any]:
        plan_code = self.plan_code

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "plan_code": plan_code,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        plan_code = d.pop("plan_code")

        reseller_service_package_change = cls(
            plan_code=plan_code,
        )

        return reseller_service_package_change
