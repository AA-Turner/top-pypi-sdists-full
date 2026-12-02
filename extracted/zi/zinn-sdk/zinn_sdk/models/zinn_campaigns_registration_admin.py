from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.zinn_campaigns_registration_admin_status import ZinnCampaignsRegistrationAdminStatus

T = TypeVar("T", bound="ZinnCampaignsRegistrationAdmin")


@_attrs_define
class ZinnCampaignsRegistrationAdmin:
    """
    Attributes:
        id (UUID):
        org_id (UUID):
        org_name (str):
        kind (str): `us_10dlc`, or `sender_<country>` for an own-sender-name request (§3.5d).
        country (str):
        sender_id (str): The requested own sender name (sender requests).
        status (ZinnCampaignsRegistrationAdminStatus):
        test (bool):
        brand_name (str):
        usecase (str):
        vendor_brand_id (str):
        vendor_brand_status (str):
        vendor_identity_status (str):
        vendor_campaign_id (str):
        vendor_campaign_status (str):
        phone_number (str):
        reason_code (str):
        vendor_reason (str):
        price_usd_micros (int):
        cost_usd_micros (int):
        refunded_usd_micros (int):
        paid_through (datetime.datetime | None):
        next_check_at (datetime.datetime | None):
        created_at (datetime.datetime):
    """

    id: UUID
    org_id: UUID
    org_name: str
    kind: str
    country: str
    sender_id: str
    status: ZinnCampaignsRegistrationAdminStatus
    test: bool
    brand_name: str
    usecase: str
    vendor_brand_id: str
    vendor_brand_status: str
    vendor_identity_status: str
    vendor_campaign_id: str
    vendor_campaign_status: str
    phone_number: str
    reason_code: str
    vendor_reason: str
    price_usd_micros: int
    cost_usd_micros: int
    refunded_usd_micros: int
    paid_through: datetime.datetime | None
    next_check_at: datetime.datetime | None
    created_at: datetime.datetime

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        org_name = self.org_name

        kind = self.kind

        country = self.country

        sender_id = self.sender_id

        status = self.status.value

        test = self.test

        brand_name = self.brand_name

        usecase = self.usecase

        vendor_brand_id = self.vendor_brand_id

        vendor_brand_status = self.vendor_brand_status

        vendor_identity_status = self.vendor_identity_status

        vendor_campaign_id = self.vendor_campaign_id

        vendor_campaign_status = self.vendor_campaign_status

        phone_number = self.phone_number

        reason_code = self.reason_code

        vendor_reason = self.vendor_reason

        price_usd_micros = self.price_usd_micros

        cost_usd_micros = self.cost_usd_micros

        refunded_usd_micros = self.refunded_usd_micros

        paid_through: None | str
        if isinstance(self.paid_through, datetime.datetime):
            paid_through = self.paid_through.isoformat()
        else:
            paid_through = self.paid_through

        next_check_at: None | str
        if isinstance(self.next_check_at, datetime.datetime):
            next_check_at = self.next_check_at.isoformat()
        else:
            next_check_at = self.next_check_at

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "org_name": org_name,
                "kind": kind,
                "country": country,
                "sender_id": sender_id,
                "status": status,
                "test": test,
                "brand_name": brand_name,
                "usecase": usecase,
                "vendor_brand_id": vendor_brand_id,
                "vendor_brand_status": vendor_brand_status,
                "vendor_identity_status": vendor_identity_status,
                "vendor_campaign_id": vendor_campaign_id,
                "vendor_campaign_status": vendor_campaign_status,
                "phone_number": phone_number,
                "reason_code": reason_code,
                "vendor_reason": vendor_reason,
                "price_usd_micros": price_usd_micros,
                "cost_usd_micros": cost_usd_micros,
                "refunded_usd_micros": refunded_usd_micros,
                "paid_through": paid_through,
                "next_check_at": next_check_at,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        org_name = d.pop("org_name")

        kind = d.pop("kind")

        country = d.pop("country")

        sender_id = d.pop("sender_id")

        status = ZinnCampaignsRegistrationAdminStatus(d.pop("status"))

        test = d.pop("test")

        brand_name = d.pop("brand_name")

        usecase = d.pop("usecase")

        vendor_brand_id = d.pop("vendor_brand_id")

        vendor_brand_status = d.pop("vendor_brand_status")

        vendor_identity_status = d.pop("vendor_identity_status")

        vendor_campaign_id = d.pop("vendor_campaign_id")

        vendor_campaign_status = d.pop("vendor_campaign_status")

        phone_number = d.pop("phone_number")

        reason_code = d.pop("reason_code")

        vendor_reason = d.pop("vendor_reason")

        price_usd_micros = d.pop("price_usd_micros")

        cost_usd_micros = d.pop("cost_usd_micros")

        refunded_usd_micros = d.pop("refunded_usd_micros")

        def _parse_paid_through(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                paid_through_type_0 = datetime.datetime.fromisoformat(data)

                return paid_through_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        paid_through = _parse_paid_through(d.pop("paid_through"))

        def _parse_next_check_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                next_check_at_type_0 = datetime.datetime.fromisoformat(data)

                return next_check_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        next_check_at = _parse_next_check_at(d.pop("next_check_at"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        zinn_campaigns_registration_admin = cls(
            id=id,
            org_id=org_id,
            org_name=org_name,
            kind=kind,
            country=country,
            sender_id=sender_id,
            status=status,
            test=test,
            brand_name=brand_name,
            usecase=usecase,
            vendor_brand_id=vendor_brand_id,
            vendor_brand_status=vendor_brand_status,
            vendor_identity_status=vendor_identity_status,
            vendor_campaign_id=vendor_campaign_id,
            vendor_campaign_status=vendor_campaign_status,
            phone_number=phone_number,
            reason_code=reason_code,
            vendor_reason=vendor_reason,
            price_usd_micros=price_usd_micros,
            cost_usd_micros=cost_usd_micros,
            refunded_usd_micros=refunded_usd_micros,
            paid_through=paid_through,
            next_check_at=next_check_at,
            created_at=created_at,
        )

        return zinn_campaigns_registration_admin
