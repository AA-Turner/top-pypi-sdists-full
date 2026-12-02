from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.pro_discount_code import ProDiscountCode


T = TypeVar("T", bound="ProDiscountIssued")


@_attrs_define
class ProDiscountIssued:
    """
    Attributes:
        product (str):
        created (bool):
        code (ProDiscountCode): One personal, single-use code. The code itself is a credential worth one purchase.
    """

    product: str
    created: bool
    code: ProDiscountCode

    def to_dict(self) -> dict[str, Any]:
        product = self.product

        created = self.created

        code = self.code.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "product": product,
                "created": created,
                "code": code,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.pro_discount_code import ProDiscountCode  # noqa: PLC0415

        d = dict(src_dict)
        product = d.pop("product")

        created = d.pop("created")

        code = ProDiscountCode.from_dict(d.pop("code"))

        pro_discount_issued = cls(
            product=product,
            created=created,
            code=code,
        )

        return pro_discount_issued
