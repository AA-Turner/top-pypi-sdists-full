from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_import_output import SiteImportOutput
from ..models.site_import_source import SiteImportSource
from ..models.site_import_status import SiteImportStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteImport")


@_attrs_define
class SiteImport:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        source (SiteImportSource): Where the content comes from. ⛔ Deliberately not the same enum as a site's `source`:
            that one records what a site was built from, for ever, while this selects a fetch strategy and grows a value
            each time another migration source is supported.
        output (SiteImportOutput): What the import produces. Both are supported; neither is a default.
        status (SiteImportStatus): `fetching` and `building` are separate states rather than one `running` because they
            fail for opposite reasons and the customer's next action differs — a stall in `fetching` is the archive
            throttling us (wait), a failure in `building` is our parser (tell support).
        source_domain (str):
        urls_total (int):
        urls_done (int):
        urls_failed (int):
        progress_percent (int): For a progress bar only. The per-URL counters are the primary display, because a
            percentage cannot say *which* step.
        requests_spent (int):
        request_budget (int):
        budget_exhausted (bool): True when the job stopped because it ran out of requests. Surfaced deliberately — it
            otherwise looks identical to a job that finished, and the customer's next action depends on telling them apart.
        created_at (datetime.datetime):
        can_cancel (bool):
        site_id (str | Unset): The site this import lands on, or empty. Empty is a real outcome, not an error: an aged-
            domain restore produces a downloadable bundle and the customer picks the target afterwards.
        status_reason (str | Unset): A machine code the dashboard renders through its own catalogue — never an English
            sentence composed by the engine, which could not be shown to the other 57 locales.
        target_domain (str | Unset):
        snapshot_day (str | Unset):
        crawl_depth (int | Unset):
        detected_platform (str | Unset): What the archived site was built on, once the crawl has seen a page — the same
            codes as `ArchivePlatform.platform`. ⛔ Empty means *not established*, never *plain HTML*; the two lead a
            customer to different expectations.
        pre_restore_backup_id (str | Unset): The safety backup taken of the target site immediately before this restore
            overwrote it. ⚖️ Owner ruling 2026-09-08: a restore onto a site that already has content is gated behind a
            backup. Empty when none was taken — no site attached, or a platform that cannot produce our archive — which the
            job screen states rather than implying.
        bundle_bytes (int | Unset):
        started_at (datetime.datetime | None | Unset):
        finished_at (datetime.datetime | None | Unset):
    """

    id: UUID
    source: SiteImportSource
    output: SiteImportOutput
    status: SiteImportStatus
    source_domain: str
    urls_total: int
    urls_done: int
    urls_failed: int
    progress_percent: int
    requests_spent: int
    request_budget: int
    budget_exhausted: bool
    created_at: datetime.datetime
    can_cancel: bool
    site_id: str | Unset = UNSET
    status_reason: str | Unset = UNSET
    target_domain: str | Unset = UNSET
    snapshot_day: str | Unset = UNSET
    crawl_depth: int | Unset = UNSET
    detected_platform: str | Unset = UNSET
    pre_restore_backup_id: str | Unset = UNSET
    bundle_bytes: int | Unset = UNSET
    started_at: datetime.datetime | None | Unset = UNSET
    finished_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        source = self.source.value

        output = self.output.value

        status = self.status.value

        source_domain = self.source_domain

        urls_total = self.urls_total

        urls_done = self.urls_done

        urls_failed = self.urls_failed

        progress_percent = self.progress_percent

        requests_spent = self.requests_spent

        request_budget = self.request_budget

        budget_exhausted = self.budget_exhausted

        created_at = self.created_at.isoformat()

        can_cancel = self.can_cancel

        site_id = self.site_id

        status_reason = self.status_reason

        target_domain = self.target_domain

        snapshot_day = self.snapshot_day

        crawl_depth = self.crawl_depth

        detected_platform = self.detected_platform

        pre_restore_backup_id = self.pre_restore_backup_id

        bundle_bytes = self.bundle_bytes

        started_at: None | str | Unset
        if isinstance(self.started_at, Unset):
            started_at = UNSET
        elif isinstance(self.started_at, datetime.datetime):
            started_at = self.started_at.isoformat()
        else:
            started_at = self.started_at

        finished_at: None | str | Unset
        if isinstance(self.finished_at, Unset):
            finished_at = UNSET
        elif isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "source": source,
                "output": output,
                "status": status,
                "source_domain": source_domain,
                "urls_total": urls_total,
                "urls_done": urls_done,
                "urls_failed": urls_failed,
                "progress_percent": progress_percent,
                "requests_spent": requests_spent,
                "request_budget": request_budget,
                "budget_exhausted": budget_exhausted,
                "created_at": created_at,
                "can_cancel": can_cancel,
            }
        )
        if site_id is not UNSET:
            field_dict["site_id"] = site_id
        if status_reason is not UNSET:
            field_dict["status_reason"] = status_reason
        if target_domain is not UNSET:
            field_dict["target_domain"] = target_domain
        if snapshot_day is not UNSET:
            field_dict["snapshot_day"] = snapshot_day
        if crawl_depth is not UNSET:
            field_dict["crawl_depth"] = crawl_depth
        if detected_platform is not UNSET:
            field_dict["detected_platform"] = detected_platform
        if pre_restore_backup_id is not UNSET:
            field_dict["pre_restore_backup_id"] = pre_restore_backup_id
        if bundle_bytes is not UNSET:
            field_dict["bundle_bytes"] = bundle_bytes
        if started_at is not UNSET:
            field_dict["started_at"] = started_at
        if finished_at is not UNSET:
            field_dict["finished_at"] = finished_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        source = SiteImportSource(d.pop("source"))

        output = SiteImportOutput(d.pop("output"))

        status = SiteImportStatus(d.pop("status"))

        source_domain = d.pop("source_domain")

        urls_total = d.pop("urls_total")

        urls_done = d.pop("urls_done")

        urls_failed = d.pop("urls_failed")

        progress_percent = d.pop("progress_percent")

        requests_spent = d.pop("requests_spent")

        request_budget = d.pop("request_budget")

        budget_exhausted = d.pop("budget_exhausted")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        can_cancel = d.pop("can_cancel")

        site_id = d.pop("site_id", UNSET)

        status_reason = d.pop("status_reason", UNSET)

        target_domain = d.pop("target_domain", UNSET)

        snapshot_day = d.pop("snapshot_day", UNSET)

        crawl_depth = d.pop("crawl_depth", UNSET)

        detected_platform = d.pop("detected_platform", UNSET)

        pre_restore_backup_id = d.pop("pre_restore_backup_id", UNSET)

        bundle_bytes = d.pop("bundle_bytes", UNSET)

        def _parse_started_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                started_at_type_0 = datetime.datetime.fromisoformat(data)

                return started_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        started_at = _parse_started_at(d.pop("started_at", UNSET))

        def _parse_finished_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                finished_at_type_0 = datetime.datetime.fromisoformat(data)

                return finished_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        finished_at = _parse_finished_at(d.pop("finished_at", UNSET))

        site_import = cls(
            id=id,
            source=source,
            output=output,
            status=status,
            source_domain=source_domain,
            urls_total=urls_total,
            urls_done=urls_done,
            urls_failed=urls_failed,
            progress_percent=progress_percent,
            requests_spent=requests_spent,
            request_budget=request_budget,
            budget_exhausted=budget_exhausted,
            created_at=created_at,
            can_cancel=can_cancel,
            site_id=site_id,
            status_reason=status_reason,
            target_domain=target_domain,
            snapshot_day=snapshot_day,
            crawl_depth=crawl_depth,
            detected_platform=detected_platform,
            pre_restore_backup_id=pre_restore_backup_id,
            bundle_bytes=bundle_bytes,
            started_at=started_at,
            finished_at=finished_at,
        )

        site_import.additional_properties = d
        return site_import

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
