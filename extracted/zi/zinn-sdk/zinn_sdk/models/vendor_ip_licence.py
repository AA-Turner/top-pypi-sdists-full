from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.vendor_ip_licence_verdict import VendorIpLicenceVerdict

T = TypeVar("T", bound="VendorIpLicence")


@_attrs_define
class VendorIpLicence:
    """One licence we are billed for at a vendor, as the **vendor** reports it, plus the verdict reconciliation reached. ⛔
    Nothing here is a secret: an IP licence is an entitlement attached to an address and has no key material at all.

        Attributes:
            id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            vendor (str): Which vendor holds it. `cloudlinux` today. Example: cloudlinux.
            vendor_ref (str): How the vendor addresses this licence — its own row id where it has one. This is what a
                release quotes, so it is never anything we derived ourselves.
            ip (str): The address the licence is attached to, and the join key to our fleet. Example: 188.245.178.111.
            product_code (str): The vendor's product code — `CLP` is CloudLinux OS Shared PRO. Example: CLP.
            product_name (str):
            hostname (str): What the licensed machine calls itself, per the vendor. Empty when it has never said — which for
                a licence that should be in use is itself a signal.
            registered_at (datetime.datetime | None):
            last_seen_at (datetime.datetime | None): When the vendor last heard from the licensed machine. ⛔ `null` means
                **unknown**, never "never" — only the vendor's panel surface reports it, so a null is routinely "we could not
                ask". No licence is judged `stale` from a null.
            billable (bool | None): The vendor's own answer to "are you charging us for this?". ⛔ Tri-state: `null` is "the
                surface did not say", which is not `false`.
            verdict (VendorIpLicenceVerdict): `spare` — we pay and the licence is attached to NO address at all: a
                deliberate warm spare held in the seat pool for the next box. ⛔ Not `orphaned`, and the distinction is the whole
                reason this member exists (W41-Y, D22580): `orphaned`'s documented remedy is a ReleaseLicense, which is
                precisely what leaves the address empty — so before this value existed, following the alert's own instruction
                made the alert fire for ever, about a licence bound to nothing. A spare still costs ~$92/month and is counted
                like any other row; what it is not is waste. `orphaned` — we pay and no worker of ours has this address or
                hostname. `stale` — a worker has it, but the vendor has not heard from the box in over a week. `double_paid` —
                an unused account-level key seat already covers this box, so this IP licence is a second charge for a machine
                that is already licensed. `unknown` — matched to a worker, but the vendor reported no check-in, so we cannot say
                whether anything is using it.
            worker_id (None | UUID): The worker this licence was matched to, null when none was found.
            monthly_minor (int | None): Monthly cost in integer minor units (§2.8 — money is never a float). `null` when the
                vendor publishes no price on a surface we can read, which is not free.
            currency (str):  Example: USD.
            first_seen_at (datetime.datetime): When reconciliation first saw it — not when it was bought. A licence bought
                by hand in the vendor's panel appears here on the next sweep, and the gap between the two dates is worth seeing.
            last_reconciled_at (datetime.datetime | None):
            notes (str): Why the verdict is what it is, in one line, for the operator.
    """

    id: UUID
    vendor: str
    vendor_ref: str
    ip: str
    product_code: str
    product_name: str
    hostname: str
    registered_at: datetime.datetime | None
    last_seen_at: datetime.datetime | None
    billable: bool | None
    verdict: VendorIpLicenceVerdict
    worker_id: None | UUID
    monthly_minor: int | None
    currency: str
    first_seen_at: datetime.datetime
    last_reconciled_at: datetime.datetime | None
    notes: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        vendor = self.vendor

        vendor_ref = self.vendor_ref

        ip = self.ip

        product_code = self.product_code

        product_name = self.product_name

        hostname = self.hostname

        registered_at: None | str
        if isinstance(self.registered_at, datetime.datetime):
            registered_at = self.registered_at.isoformat()
        else:
            registered_at = self.registered_at

        last_seen_at: None | str
        if isinstance(self.last_seen_at, datetime.datetime):
            last_seen_at = self.last_seen_at.isoformat()
        else:
            last_seen_at = self.last_seen_at

        billable: bool | None
        billable = self.billable

        verdict = self.verdict.value

        worker_id: None | str
        if isinstance(self.worker_id, UUID):
            worker_id = str(self.worker_id)
        else:
            worker_id = self.worker_id

        monthly_minor: int | None
        monthly_minor = self.monthly_minor

        currency = self.currency

        first_seen_at = self.first_seen_at.isoformat()

        last_reconciled_at: None | str
        if isinstance(self.last_reconciled_at, datetime.datetime):
            last_reconciled_at = self.last_reconciled_at.isoformat()
        else:
            last_reconciled_at = self.last_reconciled_at

        notes = self.notes

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "vendor": vendor,
                "vendor_ref": vendor_ref,
                "ip": ip,
                "product_code": product_code,
                "product_name": product_name,
                "hostname": hostname,
                "registered_at": registered_at,
                "last_seen_at": last_seen_at,
                "billable": billable,
                "verdict": verdict,
                "worker_id": worker_id,
                "monthly_minor": monthly_minor,
                "currency": currency,
                "first_seen_at": first_seen_at,
                "last_reconciled_at": last_reconciled_at,
                "notes": notes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        vendor = d.pop("vendor")

        vendor_ref = d.pop("vendor_ref")

        ip = d.pop("ip")

        product_code = d.pop("product_code")

        product_name = d.pop("product_name")

        hostname = d.pop("hostname")

        def _parse_registered_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                registered_at_type_0 = datetime.datetime.fromisoformat(data)

                return registered_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        registered_at = _parse_registered_at(d.pop("registered_at"))

        def _parse_last_seen_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_seen_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_seen_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_seen_at = _parse_last_seen_at(d.pop("last_seen_at"))

        def _parse_billable(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        billable = _parse_billable(d.pop("billable"))

        verdict = VendorIpLicenceVerdict(d.pop("verdict"))

        def _parse_worker_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                worker_id_type_1 = UUID(data)

                return worker_id_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        worker_id = _parse_worker_id(d.pop("worker_id"))

        def _parse_monthly_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        monthly_minor = _parse_monthly_minor(d.pop("monthly_minor"))

        currency = d.pop("currency")

        first_seen_at = datetime.datetime.fromisoformat(d.pop("first_seen_at"))

        def _parse_last_reconciled_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_reconciled_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_reconciled_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_reconciled_at = _parse_last_reconciled_at(d.pop("last_reconciled_at"))

        notes = d.pop("notes")

        vendor_ip_licence = cls(
            id=id,
            vendor=vendor,
            vendor_ref=vendor_ref,
            ip=ip,
            product_code=product_code,
            product_name=product_name,
            hostname=hostname,
            registered_at=registered_at,
            last_seen_at=last_seen_at,
            billable=billable,
            verdict=verdict,
            worker_id=worker_id,
            monthly_minor=monthly_minor,
            currency=currency,
            first_seen_at=first_seen_at,
            last_reconciled_at=last_reconciled_at,
            notes=notes,
        )

        vendor_ip_licence.additional_properties = d
        return vendor_ip_licence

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
