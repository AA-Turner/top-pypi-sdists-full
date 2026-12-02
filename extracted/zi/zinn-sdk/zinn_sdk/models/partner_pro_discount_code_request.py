from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="PartnerProDiscountCodeRequest")


@_attrs_define
class PartnerProDiscountCodeRequest:
    """
    Attributes:
        external_id (str):  Example: v1-10442.
        email (str):
        product (str):  Example: tranzly.
        hosting_in_good_standing (bool): Your assertion, on every call, that this customer holds a paid hosting plan in
            good standing with you now. `false` is refused.
    """

    external_id: str
    email: str
    product: str
    hosting_in_good_standing: bool

    def to_dict(self) -> dict[str, Any]:
        external_id = self.external_id

        email = self.email

        product = self.product

        hosting_in_good_standing = self.hosting_in_good_standing

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "external_id": external_id,
                "email": email,
                "product": product,
                "hosting_in_good_standing": hosting_in_good_standing,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        external_id = d.pop("external_id")

        email = d.pop("email")

        product = d.pop("product")

        hosting_in_good_standing = d.pop("hosting_in_good_standing")

        partner_pro_discount_code_request = cls(
            external_id=external_id,
            email=email,
            product=product,
            hosting_in_good_standing=hosting_in_good_standing,
        )

        return partner_pro_discount_code_request
