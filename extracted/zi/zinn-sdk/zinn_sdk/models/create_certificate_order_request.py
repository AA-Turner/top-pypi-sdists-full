from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="CreateCertificateOrderRequest")


@_attrs_define
class CreateCertificateOrderRequest:
    """
    Attributes:
        product_code (str):
        common_name (str): The primary domain. A leading `*.` is a wildcard and is refused on a product that does not
            cover one — the authority would accept it at order time and refuse it at issuance, after charging.
        currency (str):
        period_years (int | Unset):  Default: 1.
        domains (list[str] | Unset): Additional names. ⛔ Capped by the product's `included_domains` — what the **price**
            covers — not by what the authority would technically allow, because it bills names beyond the included count
            separately.
        org_id (UUID | Unset): The org that buys the certificate. Optional for a caller in one org (or an API key, which
            acts in its own org); a caller in several names it here or in the `X-Zinn-Org` header, otherwise the order is a
            `422` `refusal.agencyboard.orgIdRequired`. Naming an org where the caller does not hold `billing.payment.manage`
            is a `403`.
    """

    product_code: str
    common_name: str
    currency: str
    period_years: int | Unset = 1
    domains: list[str] | Unset = UNSET
    org_id: UUID | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        product_code = self.product_code

        common_name = self.common_name

        currency = self.currency

        period_years = self.period_years

        domains: list[str] | Unset = UNSET
        if not isinstance(self.domains, Unset):
            domains = self.domains

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "product_code": product_code,
                "common_name": common_name,
                "currency": currency,
            }
        )
        if period_years is not UNSET:
            field_dict["period_years"] = period_years
        if domains is not UNSET:
            field_dict["domains"] = domains
        if org_id is not UNSET:
            field_dict["org_id"] = org_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        product_code = d.pop("product_code")

        common_name = d.pop("common_name")

        currency = d.pop("currency")

        period_years = d.pop("period_years", UNSET)

        domains = cast(list[str], d.pop("domains", UNSET))

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        create_certificate_order_request = cls(
            product_code=product_code,
            common_name=common_name,
            currency=currency,
            period_years=period_years,
            domains=domains,
            org_id=org_id,
        )

        return create_certificate_order_request
