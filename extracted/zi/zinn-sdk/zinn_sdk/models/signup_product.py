from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.signup_product_free_quota_type_1 import SignupProductFreeQuotaType1


T = TypeVar("T", bound="SignupProduct")


@_attrs_define
class SignupProduct:
    """
    Attributes:
        product (str): The slug as asked.
        free_quota (None | SignupProductFreeQuotaType1): The enforced free tier, or null when the product has no counted
            one.
    """

    product: str
    free_quota: None | SignupProductFreeQuotaType1

    def to_dict(self) -> dict[str, Any]:
        from ..models.signup_product_free_quota_type_1 import SignupProductFreeQuotaType1  # noqa: PLC0415

        product = self.product

        free_quota: dict[str, Any] | None
        if isinstance(self.free_quota, SignupProductFreeQuotaType1):
            free_quota = self.free_quota.to_dict()
        else:
            free_quota = self.free_quota

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "product": product,
                "free_quota": free_quota,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.signup_product_free_quota_type_1 import SignupProductFreeQuotaType1  # noqa: PLC0415

        d = dict(src_dict)
        product = d.pop("product")

        def _parse_free_quota(data: object) -> None | SignupProductFreeQuotaType1:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                free_quota_type_1 = SignupProductFreeQuotaType1.from_dict(data)

                return free_quota_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SignupProductFreeQuotaType1, data)

        free_quota = _parse_free_quota(d.pop("free_quota"))

        signup_product = cls(
            product=product,
            free_quota=free_quota,
        )

        return signup_product
