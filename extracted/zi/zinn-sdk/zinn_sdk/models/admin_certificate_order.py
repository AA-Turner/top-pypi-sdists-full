from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.admin_certificate_order_state import AdminCertificateOrderState

T = TypeVar("T", bound="AdminCertificateOrder")


@_attrs_define
class AdminCertificateOrder:
    """One order as staff see it. ⛔ The certificate and chain are omitted deliberately — public material, but bulky, and
    nobody triaging a queue needs them; the customer endpoint returns them to the org that bought them.

        Attributes:
            id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            product_code (str):
            product_name (str): The certificate authority's own name for the product (`PositiveSSL`), the one the customer
                sees. Staff read this; `product_code` stays for matching.
            state (AdminCertificateOrderState):
            common_name (str):
            domains (list[str]):
            period_years (int):
            price_minor (int):
            currency (str):
            message (str):
            created_at (datetime.datetime):
            ordered_at (datetime.datetime | None):
            issued_at (datetime.datetime | None):
            expires_at (datetime.datetime | None):
    """

    id: UUID
    org_id: UUID
    product_code: str
    product_name: str
    state: AdminCertificateOrderState
    common_name: str
    domains: list[str]
    period_years: int
    price_minor: int
    currency: str
    message: str
    created_at: datetime.datetime
    ordered_at: datetime.datetime | None
    issued_at: datetime.datetime | None
    expires_at: datetime.datetime | None

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        product_code = self.product_code

        product_name = self.product_name

        state = self.state.value

        common_name = self.common_name

        domains = self.domains

        period_years = self.period_years

        price_minor = self.price_minor

        currency = self.currency

        message = self.message

        created_at = self.created_at.isoformat()

        ordered_at: None | str
        if isinstance(self.ordered_at, datetime.datetime):
            ordered_at = self.ordered_at.isoformat()
        else:
            ordered_at = self.ordered_at

        issued_at: None | str
        if isinstance(self.issued_at, datetime.datetime):
            issued_at = self.issued_at.isoformat()
        else:
            issued_at = self.issued_at

        expires_at: None | str
        if isinstance(self.expires_at, datetime.datetime):
            expires_at = self.expires_at.isoformat()
        else:
            expires_at = self.expires_at

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "product_code": product_code,
                "product_name": product_name,
                "state": state,
                "common_name": common_name,
                "domains": domains,
                "period_years": period_years,
                "price_minor": price_minor,
                "currency": currency,
                "message": message,
                "created_at": created_at,
                "ordered_at": ordered_at,
                "issued_at": issued_at,
                "expires_at": expires_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        product_code = d.pop("product_code")

        product_name = d.pop("product_name")

        state = AdminCertificateOrderState(d.pop("state"))

        common_name = d.pop("common_name")

        domains = cast(list[str], d.pop("domains"))

        period_years = d.pop("period_years")

        price_minor = d.pop("price_minor")

        currency = d.pop("currency")

        message = d.pop("message")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_ordered_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ordered_at_type_0 = datetime.datetime.fromisoformat(data)

                return ordered_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        ordered_at = _parse_ordered_at(d.pop("ordered_at"))

        def _parse_issued_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                issued_at_type_0 = datetime.datetime.fromisoformat(data)

                return issued_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        issued_at = _parse_issued_at(d.pop("issued_at"))

        def _parse_expires_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                expires_at_type_0 = datetime.datetime.fromisoformat(data)

                return expires_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        expires_at = _parse_expires_at(d.pop("expires_at"))

        admin_certificate_order = cls(
            id=id,
            org_id=org_id,
            product_code=product_code,
            product_name=product_name,
            state=state,
            common_name=common_name,
            domains=domains,
            period_years=period_years,
            price_minor=price_minor,
            currency=currency,
            message=message,
            created_at=created_at,
            ordered_at=ordered_at,
            issued_at=issued_at,
            expires_at=expires_at,
        )

        return admin_certificate_order
