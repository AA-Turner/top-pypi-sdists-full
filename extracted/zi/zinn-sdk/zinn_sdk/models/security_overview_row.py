from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.malware_status import MalwareStatus

T = TypeVar("T", bound="SecurityOverviewRow")


@_attrs_define
class SecurityOverviewRow:
    """One site in the staff triage queue (see `listSecurityOverview`). Carries the finding **count**, not the paths.

    Attributes:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        site_domain (str):
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_name (str): The owning organization's name. Empty when the org row is missing — honest, and it renders
            blank, where a placeholder would be untranslated English in 57 locales.
        product_line (str):
        site_status (str): The site's **lifecycle** status (`suspended` when paused) — a different question from
            `status`, which is the malware verdict.
        status (MalwareStatus): A site's scan verdict. There is deliberately **no** `unscanned` member: a site nothing
            has looked at yet is `clean` with `last_scan_at: null`, which is one nullable timestamp rather than a second way
            to say the same thing. Adding a member here is a breaking change for both consoles, which enumerate it.
        detections (int): Count of live findings; the detail list is `getSiteSecurity`.
        last_scan_at (datetime.datetime | None): When a scan last **completed**. `null` = never scanned — which, paired
            with `status: clean` (the value a row is created with), is how "no verdict yet" is spelled. A consumer that
            reads `status` alone reports a site nobody has looked at as verified clean.
        scan_unavailable_reason (str): Why no scan was **attempted** — a stable machine identifier the consoles localise
            (`SCAN_UNAVAILABLE_VENDOR`, `SCANNER_NOT_CONFIGURED`, `mail_only`), empty when a scan was attempted.
            Distinguishes *nobody has looked yet* from *we cannot look at this one*; only the second needs an operator.
        last_scan_error (str): The **raw driver transcript** of the last failed attempt; empty when none failed. Staff-
            only, and deliberately not on `SiteSecurity`: it names the upstream vendor, the HTTP status, the reseller
            package or the worker host's address, which is everything an operator needs and nothing a tenant may be shown.
            The customer's endpoint carries the classified `last_scan_error_code` instead.
        warned_at (datetime.datetime | None): When the customer was last warned. `null` = never.
        grace_ends_at (datetime.datetime | None): When the grace window closes and the ladder may suspend the site.
            `null` = no grace running (never warned, or stood down after a clean scan).
        suspended_for_malware (bool): True when **this ladder** took the site offline, so *Resume* is the right control.
            A non-payment suspension is never resumable from this queue.
    """

    site_id: UUID
    site_domain: str
    org_id: UUID
    org_name: str
    product_line: str
    site_status: str
    status: MalwareStatus
    detections: int
    last_scan_at: datetime.datetime | None
    scan_unavailable_reason: str
    last_scan_error: str
    warned_at: datetime.datetime | None
    grace_ends_at: datetime.datetime | None
    suspended_for_malware: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        site_domain = self.site_domain

        org_id = str(self.org_id)

        org_name = self.org_name

        product_line = self.product_line

        site_status = self.site_status

        status = self.status.value

        detections = self.detections

        last_scan_at: None | str
        if isinstance(self.last_scan_at, datetime.datetime):
            last_scan_at = self.last_scan_at.isoformat()
        else:
            last_scan_at = self.last_scan_at

        scan_unavailable_reason = self.scan_unavailable_reason

        last_scan_error = self.last_scan_error

        warned_at: None | str
        if isinstance(self.warned_at, datetime.datetime):
            warned_at = self.warned_at.isoformat()
        else:
            warned_at = self.warned_at

        grace_ends_at: None | str
        if isinstance(self.grace_ends_at, datetime.datetime):
            grace_ends_at = self.grace_ends_at.isoformat()
        else:
            grace_ends_at = self.grace_ends_at

        suspended_for_malware = self.suspended_for_malware

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "site_domain": site_domain,
                "org_id": org_id,
                "org_name": org_name,
                "product_line": product_line,
                "site_status": site_status,
                "status": status,
                "detections": detections,
                "last_scan_at": last_scan_at,
                "scan_unavailable_reason": scan_unavailable_reason,
                "last_scan_error": last_scan_error,
                "warned_at": warned_at,
                "grace_ends_at": grace_ends_at,
                "suspended_for_malware": suspended_for_malware,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        site_domain = d.pop("site_domain")

        org_id = UUID(d.pop("org_id"))

        org_name = d.pop("org_name")

        product_line = d.pop("product_line")

        site_status = d.pop("site_status")

        status = MalwareStatus(d.pop("status"))

        detections = d.pop("detections")

        def _parse_last_scan_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_scan_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_scan_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_scan_at = _parse_last_scan_at(d.pop("last_scan_at"))

        scan_unavailable_reason = d.pop("scan_unavailable_reason")

        last_scan_error = d.pop("last_scan_error")

        def _parse_warned_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                warned_at_type_0 = datetime.datetime.fromisoformat(data)

                return warned_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        warned_at = _parse_warned_at(d.pop("warned_at"))

        def _parse_grace_ends_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                grace_ends_at_type_0 = datetime.datetime.fromisoformat(data)

                return grace_ends_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        grace_ends_at = _parse_grace_ends_at(d.pop("grace_ends_at"))

        suspended_for_malware = d.pop("suspended_for_malware")

        security_overview_row = cls(
            site_id=site_id,
            site_domain=site_domain,
            org_id=org_id,
            org_name=org_name,
            product_line=product_line,
            site_status=site_status,
            status=status,
            detections=detections,
            last_scan_at=last_scan_at,
            scan_unavailable_reason=scan_unavailable_reason,
            last_scan_error=last_scan_error,
            warned_at=warned_at,
            grace_ends_at=grace_ends_at,
            suspended_for_malware=suspended_for_malware,
        )

        security_overview_row.additional_properties = d
        return security_overview_row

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
