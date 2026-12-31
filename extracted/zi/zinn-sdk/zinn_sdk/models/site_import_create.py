from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.site_import_output import SiteImportOutput
from ..models.site_import_source import SiteImportSource
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteImportCreate")


@_attrs_define
class SiteImportCreate:
    """
    Attributes:
        source (SiteImportSource): Where the content comes from. ⛔ Deliberately not the same enum as a site's `source`:
            that one records what a site was built from, for ever, while this selects a fetch strategy and grows a value
            each time another migration source is supported.
        output (SiteImportOutput): What the import produces. Both are supported; neither is a default.
        source_domain (str): The domain whose archive to restore, or — for `archive_url` — the URL of the archive to
            migrate in.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        target_domain (str | Unset): The domain the result is served on. Defaults to `source_domain`.
        site_id (None | Unset | UUID): Restore into an existing site. Omit to produce a bundle and choose the target
            later.
        snapshot_day (datetime.date | Unset): Which day's snapshot to restore. **Required for `wayback`** — the most
            recent capture of an expired domain is usually a parking page, so there is no safe default.
        crawl_depth (int | Unset):  Default: 2.
        request_budget (int | Unset): The hard ceiling on requests this job may make against the source. Bounded per job
            so one 400,000-capture domain cannot consume the platform's whole archive allowance. Default: 2000.
        ownership_attested (bool | Unset): ⚠️ The customer's assertion that they control the domain, recorded because it
            cannot be reconstructed afterwards. It is **not** a legal control and is not presented as one. Default: False.
        confirm_without_backup (bool | Unset): Go on although no backup of the target site can be made. The import
            replaces the site's files. Where we can back the site up we always do that first and this field changes nothing.
            Where we cannot, the request is refused with 422 and the code `backup_not_possible` or `backup_not_connected`
            until this is true, except while the site is still being set up. Ask the site's owner before sending true. A
            site that is not on our servers is always refused with 422 and the code `site_hosted_elsewhere`; leave `site_id`
            out to get a download. Default: False.
    """

    source: SiteImportSource
    output: SiteImportOutput
    source_domain: str
    org_id: UUID | Unset = UNSET
    target_domain: str | Unset = UNSET
    site_id: None | Unset | UUID = UNSET
    snapshot_day: datetime.date | Unset = UNSET
    crawl_depth: int | Unset = 2
    request_budget: int | Unset = 2000
    ownership_attested: bool | Unset = False
    confirm_without_backup: bool | Unset = False

    def to_dict(self) -> dict[str, Any]:
        source = self.source.value

        output = self.output.value

        source_domain = self.source_domain

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        target_domain = self.target_domain

        site_id: None | str | Unset
        if isinstance(self.site_id, Unset):
            site_id = UNSET
        elif isinstance(self.site_id, UUID):
            site_id = str(self.site_id)
        else:
            site_id = self.site_id

        snapshot_day: str | Unset = UNSET
        if not isinstance(self.snapshot_day, Unset):
            snapshot_day = self.snapshot_day.isoformat()

        crawl_depth = self.crawl_depth

        request_budget = self.request_budget

        ownership_attested = self.ownership_attested

        confirm_without_backup = self.confirm_without_backup

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "source": source,
                "output": output,
                "source_domain": source_domain,
            }
        )
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if target_domain is not UNSET:
            field_dict["target_domain"] = target_domain
        if site_id is not UNSET:
            field_dict["site_id"] = site_id
        if snapshot_day is not UNSET:
            field_dict["snapshot_day"] = snapshot_day
        if crawl_depth is not UNSET:
            field_dict["crawl_depth"] = crawl_depth
        if request_budget is not UNSET:
            field_dict["request_budget"] = request_budget
        if ownership_attested is not UNSET:
            field_dict["ownership_attested"] = ownership_attested
        if confirm_without_backup is not UNSET:
            field_dict["confirm_without_backup"] = confirm_without_backup

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        source = SiteImportSource(d.pop("source"))

        output = SiteImportOutput(d.pop("output"))

        source_domain = d.pop("source_domain")

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        target_domain = d.pop("target_domain", UNSET)

        def _parse_site_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                site_id_type_1 = UUID(data)

                return site_id_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        site_id = _parse_site_id(d.pop("site_id", UNSET))

        _snapshot_day = d.pop("snapshot_day", UNSET)
        snapshot_day: datetime.date | Unset
        if isinstance(_snapshot_day, Unset):
            snapshot_day = UNSET
        else:
            snapshot_day = datetime.date.fromisoformat(_snapshot_day)

        crawl_depth = d.pop("crawl_depth", UNSET)

        request_budget = d.pop("request_budget", UNSET)

        ownership_attested = d.pop("ownership_attested", UNSET)

        confirm_without_backup = d.pop("confirm_without_backup", UNSET)

        site_import_create = cls(
            source=source,
            output=output,
            source_domain=source_domain,
            org_id=org_id,
            target_domain=target_domain,
            site_id=site_id,
            snapshot_day=snapshot_day,
            crawl_depth=crawl_depth,
            request_budget=request_budget,
            ownership_attested=ownership_attested,
            confirm_without_backup=confirm_without_backup,
        )

        return site_import_create
