from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.migration_source_cron_job import MigrationSourceCronJob
    from ..models.migration_source_database import MigrationSourceDatabase
    from ..models.migration_source_inventory_sites_item import MigrationSourceInventorySitesItem
    from ..models.migration_source_inventory_unavailable import MigrationSourceInventoryUnavailable
    from ..models.migration_source_mailbox import MigrationSourceMailbox


T = TypeVar("T", bound="MigrationSourceInventory")


@_attrs_define
class MigrationSourceInventory:
    """
    Attributes:
        domains (list[str]):
        files (int): How many files were found. A count, not the list — a 5,000-file estate is not a form field, and the
            per-item rows are written by the job.
        databases (list[MigrationSourceDatabase]):
        mailboxes (list[MigrationSourceMailbox]):
        total_bytes (int):
        truncated (bool): True when the source stopped short of a complete listing. Reported, never swallowed.
        unavailable (MigrationSourceInventoryUnavailable): ⭐ **The most important field here**: `capability -> machine
            code`, naming what we could not look at. An empty object means "we looked and there is nothing else", which is a
            different claim from "we could not look" — and a client that renders the two the same tells a customer they have
            no mail when in fact we simply could not read it. An `ftp` source reads its database through a one-time PHP
            helper (docs/1296); when it cannot, `site_migration:databases` carries one of `bridge_php_not_run`,
            `bridge_blocked`, `bridge_site_password`, `bridge_site_unreachable`, `bridge_site_not_on_source`,
            `bridge_upload_refused`, `bridge_no_site_domain`, `bridge_no_mysql_in_php`, `bridge_config_not_found`,
            `bridge_database_login_refused` (both fixable with the `database_*` login), `bridge_database_not_mysql`,
            `bridge_query_failed`, or `ftp_login_cannot_reach_mysql` (no site address or no database config to look for).
        mailboxes_without_passwords (list[str]): The addresses no usable password was supplied for. The form points at
            exactly these rows; a create with any of them present is refused with `mailbox_passwords_required`.
        sites (list[MigrationSourceInventorySitesItem] | Unset): P4-050: the sites in the account for a whole-account
            import (`POST /v1/migrations/account-imports`), main site first. Parked domains and an addon's hidden subdomain
            are listed as `aliases` of the site whose files they serve. Empty when the panel has one site per sign-in.
        cron_jobs (list[MigrationSourceCronJob] | Unset): P4-049: the source's scheduled tasks and what the move does
            with each. Empty means "none" only when `unavailable` has no `site_migration:cron` key (`cron_list_refused`,
            `cron_not_listed_by_panel`).
    """

    domains: list[str]
    files: int
    databases: list[MigrationSourceDatabase]
    mailboxes: list[MigrationSourceMailbox]
    total_bytes: int
    truncated: bool
    unavailable: MigrationSourceInventoryUnavailable
    mailboxes_without_passwords: list[str]
    sites: list[MigrationSourceInventorySitesItem] | Unset = UNSET
    cron_jobs: list[MigrationSourceCronJob] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domains = self.domains

        files = self.files

        databases = []
        for databases_item_data in self.databases:
            databases_item = databases_item_data.to_dict()
            databases.append(databases_item)

        mailboxes = []
        for mailboxes_item_data in self.mailboxes:
            mailboxes_item = mailboxes_item_data.to_dict()
            mailboxes.append(mailboxes_item)

        total_bytes = self.total_bytes

        truncated = self.truncated

        unavailable = self.unavailable.to_dict()

        mailboxes_without_passwords = self.mailboxes_without_passwords

        sites: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.sites, Unset):
            sites = []
            for sites_item_data in self.sites:
                sites_item = sites_item_data.to_dict()
                sites.append(sites_item)

        cron_jobs: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.cron_jobs, Unset):
            cron_jobs = []
            for cron_jobs_item_data in self.cron_jobs:
                cron_jobs_item = cron_jobs_item_data.to_dict()
                cron_jobs.append(cron_jobs_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "domains": domains,
                "files": files,
                "databases": databases,
                "mailboxes": mailboxes,
                "total_bytes": total_bytes,
                "truncated": truncated,
                "unavailable": unavailable,
                "mailboxes_without_passwords": mailboxes_without_passwords,
            }
        )
        if sites is not UNSET:
            field_dict["sites"] = sites
        if cron_jobs is not UNSET:
            field_dict["cron_jobs"] = cron_jobs

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.migration_source_cron_job import MigrationSourceCronJob  # noqa: PLC0415
        from ..models.migration_source_database import MigrationSourceDatabase  # noqa: PLC0415
        from ..models.migration_source_inventory_sites_item import MigrationSourceInventorySitesItem  # noqa: PLC0415
        from ..models.migration_source_inventory_unavailable import MigrationSourceInventoryUnavailable  # noqa: PLC0415
        from ..models.migration_source_mailbox import MigrationSourceMailbox  # noqa: PLC0415

        d = dict(src_dict)
        domains = cast(list[str], d.pop("domains"))

        files = d.pop("files")

        databases = []
        _databases = d.pop("databases")
        for databases_item_data in _databases:
            databases_item = MigrationSourceDatabase.from_dict(databases_item_data)

            databases.append(databases_item)

        mailboxes = []
        _mailboxes = d.pop("mailboxes")
        for mailboxes_item_data in _mailboxes:
            mailboxes_item = MigrationSourceMailbox.from_dict(mailboxes_item_data)

            mailboxes.append(mailboxes_item)

        total_bytes = d.pop("total_bytes")

        truncated = d.pop("truncated")

        unavailable = MigrationSourceInventoryUnavailable.from_dict(d.pop("unavailable"))

        mailboxes_without_passwords = cast(list[str], d.pop("mailboxes_without_passwords"))

        _sites = d.pop("sites", UNSET)
        sites: list[MigrationSourceInventorySitesItem] | Unset = UNSET
        if _sites is not UNSET:
            sites = []
            for sites_item_data in _sites:
                sites_item = MigrationSourceInventorySitesItem.from_dict(sites_item_data)

                sites.append(sites_item)

        _cron_jobs = d.pop("cron_jobs", UNSET)
        cron_jobs: list[MigrationSourceCronJob] | Unset = UNSET
        if _cron_jobs is not UNSET:
            cron_jobs = []
            for cron_jobs_item_data in _cron_jobs:
                cron_jobs_item = MigrationSourceCronJob.from_dict(cron_jobs_item_data)

                cron_jobs.append(cron_jobs_item)

        migration_source_inventory = cls(
            domains=domains,
            files=files,
            databases=databases,
            mailboxes=mailboxes,
            total_bytes=total_bytes,
            truncated=truncated,
            unavailable=unavailable,
            mailboxes_without_passwords=mailboxes_without_passwords,
            sites=sites,
            cron_jobs=cron_jobs,
        )

        migration_source_inventory.additional_properties = d
        return migration_source_inventory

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
