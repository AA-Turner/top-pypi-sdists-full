from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.signup_product_free_quota_type_1_unit import SignupProductFreeQuotaType1Unit

T = TypeVar("T", bound="SignupProductFreeQuotaType1")


@_attrs_define
class SignupProductFreeQuotaType1:
    """
    Attributes:
        unit (SignupProductFreeQuotaType1Unit):
        count (int):
    """

    unit: SignupProductFreeQuotaType1Unit
    count: int

    def to_dict(self) -> dict[str, Any]:
        unit = self.unit.value

        count = self.count

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "unit": unit,
                "count": count,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        unit = SignupProductFreeQuotaType1Unit(d.pop("unit"))

        count = d.pop("count")

        signup_product_free_quota_type_1 = cls(
            unit=unit,
            count=count,
        )

        return signup_product_free_quota_type_1
