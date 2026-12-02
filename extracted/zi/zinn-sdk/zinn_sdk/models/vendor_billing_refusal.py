from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.vendor_billing_refusal_category import VendorBillingRefusalCategory

T = TypeVar("T", bound="VendorBillingRefusal")


@_attrs_define
class VendorBillingRefusal:
    """One provisioning call refused for a billing reason. ⛔ No money field anywhere: this records that an order was
    refused, not an amount — the figure lives on `VendorBalance`, in the vendor's own unstated units.

        Attributes:
            id (UUID): The refusal's id.
            org_id (UUID): The customer whose order was refused. Platform-side refusals carry the platform org rather than
                null.
            org_name (str): The customer's name, joined in for the console. Empty if unknown.
            vendor (str): The adapter's registry key, e.g. `twentyi`. Not a display name. Example: twentyi.
            category (VendorBillingRefusalCategory): `vendor_refused` — the vendor was called and declined for payment; an
                order died there and a customer is waiting. `preflight` — the engine refused before calling, so nothing was
                charged and no order was lost at the vendor. They need different operator actions and are deliberately not one
                value. Example: vendor_refused.
            operation (str): What was being attempted, in the **vendor's** vocabulary where there is one (`addCloudServer`),
                so it can be matched against the platform's own list of the nine separately-charged endpoints. `preflight` when
                no vendor call was made. Example: addCloudServer.
            vendor_status (int | None): The HTTP status the vendor sent. ⛔ Null for a preflight refusal — a different fact
                from `0`, and it must never render as one. Example: 400.
            vendor_code (int | None): The vendor's own numeric error code — the platform sends `2104` for "No balance
                available". Null when the body carried none. Example: 2104.
            detail (str): The sentence a human reads, already carrying the remedy. Never a raw response body and never a
                credential. Example: 20i declined the operation for payment: the reseller account balance is insufficient. Top
                up the upstream hosting balance, then retry..
            order_line_id (str): What was being bought, as the engine's own id. For compute this is the `ComputeServer` row
                id, which is also the machine's name at the vendor — so an operator can find the refused order at either end
                from this one string. Empty for a preflight refusal, which happens before any row exists.
            occurred_at (datetime.datetime): When the first refusal in this open run happened.
            last_seen_at (datetime.datetime): When the most recent one did. Equal to `occurred_at` until a repeat lands.
            occurrences (int): How many refusals this row represents. A retried activity bumps this instead of opening
                another row, so one refused order is one row however many attempts it took. Example: 1.
            resolved_at (datetime.datetime | None): Null means still open — which is exactly what the alert counts.
            resolved_by (str): Who resolved it, as an actor reference (`user:<id>`) — never a name or an email. Example:
                user:019fae66-bd19-7627-8e0d-935649e0caf3.
    """

    id: UUID
    org_id: UUID
    org_name: str
    vendor: str
    category: VendorBillingRefusalCategory
    operation: str
    vendor_status: int | None
    vendor_code: int | None
    detail: str
    order_line_id: str
    occurred_at: datetime.datetime
    last_seen_at: datetime.datetime
    occurrences: int
    resolved_at: datetime.datetime | None
    resolved_by: str

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        org_name = self.org_name

        vendor = self.vendor

        category = self.category.value

        operation = self.operation

        vendor_status: int | None
        vendor_status = self.vendor_status

        vendor_code: int | None
        vendor_code = self.vendor_code

        detail = self.detail

        order_line_id = self.order_line_id

        occurred_at = self.occurred_at.isoformat()

        last_seen_at = self.last_seen_at.isoformat()

        occurrences = self.occurrences

        resolved_at: None | str
        if isinstance(self.resolved_at, datetime.datetime):
            resolved_at = self.resolved_at.isoformat()
        else:
            resolved_at = self.resolved_at

        resolved_by = self.resolved_by

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "org_name": org_name,
                "vendor": vendor,
                "category": category,
                "operation": operation,
                "vendor_status": vendor_status,
                "vendor_code": vendor_code,
                "detail": detail,
                "order_line_id": order_line_id,
                "occurred_at": occurred_at,
                "last_seen_at": last_seen_at,
                "occurrences": occurrences,
                "resolved_at": resolved_at,
                "resolved_by": resolved_by,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        org_name = d.pop("org_name")

        vendor = d.pop("vendor")

        category = VendorBillingRefusalCategory(d.pop("category"))

        operation = d.pop("operation")

        def _parse_vendor_status(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        vendor_status = _parse_vendor_status(d.pop("vendor_status"))

        def _parse_vendor_code(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        vendor_code = _parse_vendor_code(d.pop("vendor_code"))

        detail = d.pop("detail")

        order_line_id = d.pop("order_line_id")

        occurred_at = datetime.datetime.fromisoformat(d.pop("occurred_at"))

        last_seen_at = datetime.datetime.fromisoformat(d.pop("last_seen_at"))

        occurrences = d.pop("occurrences")

        def _parse_resolved_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                resolved_at_type_0 = datetime.datetime.fromisoformat(data)

                return resolved_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        resolved_at = _parse_resolved_at(d.pop("resolved_at"))

        resolved_by = d.pop("resolved_by")

        vendor_billing_refusal = cls(
            id=id,
            org_id=org_id,
            org_name=org_name,
            vendor=vendor,
            category=category,
            operation=operation,
            vendor_status=vendor_status,
            vendor_code=vendor_code,
            detail=detail,
            order_line_id=order_line_id,
            occurred_at=occurred_at,
            last_seen_at=last_seen_at,
            occurrences=occurrences,
            resolved_at=resolved_at,
            resolved_by=resolved_by,
        )

        return vendor_billing_refusal
