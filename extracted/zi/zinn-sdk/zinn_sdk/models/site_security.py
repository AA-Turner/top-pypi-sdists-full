from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.malware_status import MalwareStatus
from ..models.site_security_last_scan_error_code import SiteSecurityLastScanErrorCode
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.malware_detection import MalwareDetection
    from ..models.resolved_malware_detection import ResolvedMalwareDetection
    from ..models.site_runtime_security import SiteRuntimeSecurity


T = TypeVar("T", bound="SiteSecurity")


@_attrs_define
class SiteSecurity:
    """A site's malware state as its owner sees it (see `getSiteSecurity`) — the stored projection a scan writes, never a
    live vendor call.

        Attributes:
            status (MalwareStatus): A site's scan verdict. There is deliberately **no** `unscanned` member: a site nothing
                has looked at yet is `clean` with `last_scan_at: null`, which is one nullable timestamp rather than a second way
                to say the same thing. Adding a member here is a breaking change for both consoles, which enumerate it.
            last_scan_at (datetime.datetime | None): When a scan last **completed**. `null` = never scanned. A scan that
                failed does not stamp this, so a stale success can never be mistaken for a fresh one.
            last_scan_files_checked (int | None): How many files the scan behind `last_scan_at` read, shown beside the scan
                time so a customer can tell a scan really ran. `null` = the scanner did not report a count (or the site was
                never scanned); never 0.
            detections (list[MalwareDetection]):
            recent_resolutions (list[ResolvedMalwareDetection]): Findings that were present and are not any more, most
                recently cleared first — the record of the protection having worked, which an all-clear alone cannot show.

                `resolved_at` alone means **the finding is gone**, not that we removed it: it is stamped when a later scan's
                complete set no longer contains the finding, which is equally true if the customer deleted the file or a deploy
                replaced it. Read `resolution` for the attribution — only `scanner_removed` licenses a client to say we took it
                away.
            clean_needs_add_on (bool): True when the site runs on the customer's own server without the paid malware clean
                add-on: `startSiteSecurityClean` refuses (422 `refusal.security.cleanNeedsAddOn`) and the card offers the add-on
                on the server page instead (A218).
            can_rescan (bool): Whether `rescanSite` will accept a request for this site: false while a scan is already
                running, false for a site that is not running at all (there is no document root to scan), and false where the
                platform cannot be scanned.

                Note it is **not** false merely because `unavailable_reason` is set: a site whose scanner has simply never been
                wired up can still be re-tried, and a retry is what picks up an operator attaching one.
            last_scan_error_code (SiteSecurityLastScanErrorCode): Why a scan that **ran** could not finish; empty when none
                has failed. Non-empty means an attempt was made against this site and broke — an unreachable host, a vendor
                error, a scan abandoned after timing out — so the site was not scanned, which is deliberately distinguishable
                from a clean result.

                A stable machine identifier for the client to localise, never a sentence, exactly like `unavailable_reason`.
                `scan_conflict` — a scan was already running, so this is not a fault and a client should say so calmly rather
                than alarmingly; `scanner_unreachable` — the host or vendor could not be reached; `scanner_missing` — we reached
                the host and no scanner is installed on it; `scan_failed` — anything else, claiming only that an attempt was
                made and did not finish.

                ⛔ **This replaced a field that carried the driver's raw message**, which put the upstream vendor's hostname, our
                reseller package number and a worker host's IP address in front of the tenant, in English, in a UI sold in 58
                languages. The raw text is retained for staff on `SecurityOverviewRow.last_scan_error`.

                ⛔ **Empty when no attempt was made.** "Nothing is set up to scan this site" is `unavailable_reason`, never this
                field: a client renders this one as a warning ("we tried to check your site and could not"), and saying that
                about an attempt that never happened tells a customer their site might be infected when nothing of the sort is
                known. The two are never both non-empty.
            unavailable_reason (str): Why **no scan was attempted**; empty when one was. A stable machine identifier for the
                client to localise, never a sentence and never a vendor name.

                `vendor_unsupported` — the hosting platform this site runs on cannot be scanned by us at all yet; `can_rescan`
                is false and `rescanSite` answers `422`. `scanner_not_configured` — the platform can be scanned but nothing is
                attached to scan *this* site yet; a retry is still accepted. `mail_only` — this domain is ours for **mailboxes
                only**; there is no website here, so there is nothing to scan and there never will be. `can_rescan` is false.

                ⛔ `mail_only` is the one value a client must render as **nothing at all** rather than as a notice. The other two
                describe unfinished wiring of ours and a customer is owed them; this one describes a mailbox, where any malware
                verdict — including a reassuring one — is a statement about a website that does not exist. The dashboard hides
                the whole card on it. It still travels on the wire so staff can tell "excluded deliberately" from "we never
                looked".

                This is a neutral statement about our wiring, not a warning about the customer's site: a client must not render
                it in the same alarming style as `last_scan_error_code`.
            runtime (SiteRuntimeSecurity): What our runtime sensor saw **happen** on this site, and whether anything was
                watching it at all. The malware fields above are a verdict on files at rest; this is the other half — a process
                opening a sensitive file, clearing a log, or making an outbound connection it should not.

                ⛔ `available: false` means **we were not looking**, and a client must render it as *not monitored* — never as
                *clear*. Our sensor is enrolled per server, so a site on a server we have not yet enrolled has the same
                *nothing* to report as a site nothing has ever attacked. Showing "no attacks detected" over the first case is a
                clean bill of health nobody earned.

                ⛔ **Every other field is absent when `available` is false**, deliberately: a `total` of `0` is a number about a
                measurement that never happened, and a zero is exactly what a reader — human or model — turns into "your site is
                quiet".

                `recent` is capped; `shown` says how many of `total` are in it, so a truncated list can never be read as the
                whole one.
            last_clean_at (datetime.datetime | None | Unset): When the platform last cleaned or quarantined malware on this
                site automatically or on *Clean now*. `null` = never needed to.
            clean_failed_at (datetime.datetime | None | Unset): Since when a clean has been **failing** (a finding the
                platform could neither clean nor move aside, such as an infected `wp-config.php`). `null` = not failing. Only
                this lets the platform restrict a site for malware.
            scheduled_scans_start_when_paid (bool | Unset): The org is on a free trial only, so the automatic daily scan
                does not run until it moves to a paid plan (the first one runs at once then). "Scan now" still works. False for
                an infected or enforced site, which stays in the rotation.
    """

    status: MalwareStatus
    last_scan_at: datetime.datetime | None
    last_scan_files_checked: int | None
    detections: list[MalwareDetection]
    recent_resolutions: list[ResolvedMalwareDetection]
    clean_needs_add_on: bool
    can_rescan: bool
    last_scan_error_code: SiteSecurityLastScanErrorCode
    unavailable_reason: str
    runtime: SiteRuntimeSecurity
    last_clean_at: datetime.datetime | None | Unset = UNSET
    clean_failed_at: datetime.datetime | None | Unset = UNSET
    scheduled_scans_start_when_paid: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status = self.status.value

        last_scan_at: None | str
        if isinstance(self.last_scan_at, datetime.datetime):
            last_scan_at = self.last_scan_at.isoformat()
        else:
            last_scan_at = self.last_scan_at

        last_scan_files_checked: int | None
        last_scan_files_checked = self.last_scan_files_checked

        detections = []
        for detections_item_data in self.detections:
            detections_item = detections_item_data.to_dict()
            detections.append(detections_item)

        recent_resolutions = []
        for recent_resolutions_item_data in self.recent_resolutions:
            recent_resolutions_item = recent_resolutions_item_data.to_dict()
            recent_resolutions.append(recent_resolutions_item)

        clean_needs_add_on = self.clean_needs_add_on

        can_rescan = self.can_rescan

        last_scan_error_code = self.last_scan_error_code.value

        unavailable_reason = self.unavailable_reason

        runtime = self.runtime.to_dict()

        last_clean_at: None | str | Unset
        if isinstance(self.last_clean_at, Unset):
            last_clean_at = UNSET
        elif isinstance(self.last_clean_at, datetime.datetime):
            last_clean_at = self.last_clean_at.isoformat()
        else:
            last_clean_at = self.last_clean_at

        clean_failed_at: None | str | Unset
        if isinstance(self.clean_failed_at, Unset):
            clean_failed_at = UNSET
        elif isinstance(self.clean_failed_at, datetime.datetime):
            clean_failed_at = self.clean_failed_at.isoformat()
        else:
            clean_failed_at = self.clean_failed_at

        scheduled_scans_start_when_paid = self.scheduled_scans_start_when_paid

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
                "last_scan_at": last_scan_at,
                "last_scan_files_checked": last_scan_files_checked,
                "detections": detections,
                "recent_resolutions": recent_resolutions,
                "clean_needs_add_on": clean_needs_add_on,
                "can_rescan": can_rescan,
                "last_scan_error_code": last_scan_error_code,
                "unavailable_reason": unavailable_reason,
                "runtime": runtime,
            }
        )
        if last_clean_at is not UNSET:
            field_dict["last_clean_at"] = last_clean_at
        if clean_failed_at is not UNSET:
            field_dict["clean_failed_at"] = clean_failed_at
        if scheduled_scans_start_when_paid is not UNSET:
            field_dict["scheduled_scans_start_when_paid"] = scheduled_scans_start_when_paid

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.malware_detection import MalwareDetection  # noqa: PLC0415
        from ..models.resolved_malware_detection import ResolvedMalwareDetection  # noqa: PLC0415
        from ..models.site_runtime_security import SiteRuntimeSecurity  # noqa: PLC0415

        d = dict(src_dict)
        status = MalwareStatus(d.pop("status"))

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

        def _parse_last_scan_files_checked(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        last_scan_files_checked = _parse_last_scan_files_checked(d.pop("last_scan_files_checked"))

        detections = []
        _detections = d.pop("detections")
        for detections_item_data in _detections:
            detections_item = MalwareDetection.from_dict(detections_item_data)

            detections.append(detections_item)

        recent_resolutions = []
        _recent_resolutions = d.pop("recent_resolutions")
        for recent_resolutions_item_data in _recent_resolutions:
            recent_resolutions_item = ResolvedMalwareDetection.from_dict(recent_resolutions_item_data)

            recent_resolutions.append(recent_resolutions_item)

        clean_needs_add_on = d.pop("clean_needs_add_on")

        can_rescan = d.pop("can_rescan")

        last_scan_error_code = SiteSecurityLastScanErrorCode(d.pop("last_scan_error_code"))

        unavailable_reason = d.pop("unavailable_reason")

        runtime = SiteRuntimeSecurity.from_dict(d.pop("runtime"))

        def _parse_last_clean_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_clean_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_clean_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_clean_at = _parse_last_clean_at(d.pop("last_clean_at", UNSET))

        def _parse_clean_failed_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                clean_failed_at_type_0 = datetime.datetime.fromisoformat(data)

                return clean_failed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        clean_failed_at = _parse_clean_failed_at(d.pop("clean_failed_at", UNSET))

        scheduled_scans_start_when_paid = d.pop("scheduled_scans_start_when_paid", UNSET)

        site_security = cls(
            status=status,
            last_scan_at=last_scan_at,
            last_scan_files_checked=last_scan_files_checked,
            detections=detections,
            recent_resolutions=recent_resolutions,
            clean_needs_add_on=clean_needs_add_on,
            can_rescan=can_rescan,
            last_scan_error_code=last_scan_error_code,
            unavailable_reason=unavailable_reason,
            runtime=runtime,
            last_clean_at=last_clean_at,
            clean_failed_at=clean_failed_at,
            scheduled_scans_start_when_paid=scheduled_scans_start_when_paid,
        )

        site_security.additional_properties = d
        return site_security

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
