from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_database_tools_item import SiteDatabaseToolsItem
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteDatabase")


@_attrs_define
class SiteDatabase:
    """A site's database size + single-use SSO links into its phpMyAdmin, File Manager and Web IDE panels (see
    `getSiteDatabase`). The figures come from the fleet worker and the panels are provisioned per host, so an un-
    provisioned site returns `available: false` with null figures and null panel URLs — never fabricated zeros or a link
    to a panel that is not there.

        Attributes:
            available (bool): Whether a host is serving this site's database + panels yet.
            size_mb (int | None): Total database size in MB; null when unavailable.
            tables (int | None): Number of tables in the database; null when unavailable.
            phpmyadmin_sso_url (None | str): HTTPS single-use SSO link into phpMyAdmin, minted on read; null when the panel
                is not provisioned. Never a non-HTTPS URL.
            filemanager_sso_url (None | str): HTTPS single-use SSO link into the File Manager, minted on read; null when the
                panel is not provisioned. Never a non-HTTPS URL.
            web_ide_sso_url (None | str): HTTPS single-use SSO link into the Web IDE — real VS Code (`code-server`) running
                in the browser against this site's files. Minted on read; null when the site is not on one of our own hosts.
                Never a non-HTTPS URL.

                The editor runs as the site's **own Linux account inside that account's CageFS jail**, one process per site, so
                its integrated terminal cannot name — let alone read — another tenant's files. That is why this is null for a
                vendor-hosted site: there is no cage of ours to run it in. A fact about the hosting, not a policy about the
                customer.
            reason (str | Unset): Why a link or a figure is missing, in words a customer can act on. `available: false`
                alone cannot distinguish "this site has no server yet" from "we could not reach the box" from "we refuse to hand
                this panel out", and those need different responses from the reader.

                ⛔ This paragraph used to end: *"the File Manager URL is null by design rather than pending: the panel on a
                worker box has a single administrator account whose home is `/`, so it cannot be scoped to one site."* That was
                true for one day and was **reversed by the owner on 2026-08-15** — the engine now mints a per-site File Manager
                token scoped to one account's home with no `chmod`. The code changed and this description did not (W22-H,
                D10418). A null File Manager URL today means the site has no box of ours to scope a home on, e.g. it is hosted
                on the managed platform — a fact about the hosting, not a policy about the customer.
            reason_code (str | Unset): A stable, machine-readable name for the reason above — the half a CLIENT should
                render. `reason` is English prose for staff, SDK consumers and support tickets; this platform ships in 58
                languages, so a client that prints `reason` to a customer has shipped English into every one of them.

                ⛔ Added by W22-H (D11371) after exactly that gap was measured: the engine composed five distinct `reason`
                values, the OpenAPI schema declared the field, and the dashboard's own `SiteDatabase` type omitted it — so every
                cause rendered as one generic "Not available for this site". A field being in the spec is not evidence anything
                reads it.

                Clients map this to their own translated string and fall back to a generic translated line for a code they do
                not know, exactly as the dashboard's migration warnings already do. Adding a value here is therefore safe and
                can never put raw English on a customer's screen.

                Values today - `site_has_no_server`, `hosting_has_no_database_panel`, `host_offers_no_database_panel`,
                `panel_host_unreachable` (retrying is sensible), `panel_cannot_open_needs_support` (retrying is futile, a human
                must intervene), `filemanager_not_on_our_fleet`. Empty string when nothing is wrong.

                ⛔ `panel_host_unreachable` and `panel_cannot_open_needs_support` are the two halves of #2840 and MUST stay
                distinct: both were reported as "try again in a few minutes", so a customer whose credential can never resolve
                was told to wait, and waiting was not the remedy.
            tools (list[SiteDatabaseToolsItem] | Unset): The per-site tools this site has a door for (open one with
                `createSitePanelSession`). On the full read it is exactly the tools whose URL is non-null; on `links=false` it
                comes from the last stored reading.
            checked_at (datetime.datetime | None | Unset): When the site's server was last asked for this reading. `null` on
                `links=false` when it has never been asked on the site's current host (a background reading has been started).
    """

    available: bool
    size_mb: int | None
    tables: int | None
    phpmyadmin_sso_url: None | str
    filemanager_sso_url: None | str
    web_ide_sso_url: None | str
    reason: str | Unset = UNSET
    reason_code: str | Unset = UNSET
    tools: list[SiteDatabaseToolsItem] | Unset = UNSET
    checked_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        available = self.available

        size_mb: int | None
        size_mb = self.size_mb

        tables: int | None
        tables = self.tables

        phpmyadmin_sso_url: None | str
        phpmyadmin_sso_url = self.phpmyadmin_sso_url

        filemanager_sso_url: None | str
        filemanager_sso_url = self.filemanager_sso_url

        web_ide_sso_url: None | str
        web_ide_sso_url = self.web_ide_sso_url

        reason = self.reason

        reason_code = self.reason_code

        tools: list[str] | Unset = UNSET
        if not isinstance(self.tools, Unset):
            tools = []
            for tools_item_data in self.tools:
                tools_item = tools_item_data.value
                tools.append(tools_item)

        checked_at: None | str | Unset
        if isinstance(self.checked_at, Unset):
            checked_at = UNSET
        elif isinstance(self.checked_at, datetime.datetime):
            checked_at = self.checked_at.isoformat()
        else:
            checked_at = self.checked_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "available": available,
                "size_mb": size_mb,
                "tables": tables,
                "phpmyadmin_sso_url": phpmyadmin_sso_url,
                "filemanager_sso_url": filemanager_sso_url,
                "web_ide_sso_url": web_ide_sso_url,
            }
        )
        if reason is not UNSET:
            field_dict["reason"] = reason
        if reason_code is not UNSET:
            field_dict["reason_code"] = reason_code
        if tools is not UNSET:
            field_dict["tools"] = tools
        if checked_at is not UNSET:
            field_dict["checked_at"] = checked_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        available = d.pop("available")

        def _parse_size_mb(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        size_mb = _parse_size_mb(d.pop("size_mb"))

        def _parse_tables(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        tables = _parse_tables(d.pop("tables"))

        def _parse_phpmyadmin_sso_url(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        phpmyadmin_sso_url = _parse_phpmyadmin_sso_url(d.pop("phpmyadmin_sso_url"))

        def _parse_filemanager_sso_url(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        filemanager_sso_url = _parse_filemanager_sso_url(d.pop("filemanager_sso_url"))

        def _parse_web_ide_sso_url(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        web_ide_sso_url = _parse_web_ide_sso_url(d.pop("web_ide_sso_url"))

        reason = d.pop("reason", UNSET)

        reason_code = d.pop("reason_code", UNSET)

        _tools = d.pop("tools", UNSET)
        tools: list[SiteDatabaseToolsItem] | Unset = UNSET
        if _tools is not UNSET:
            tools = []
            for tools_item_data in _tools:
                tools_item = SiteDatabaseToolsItem(tools_item_data)

                tools.append(tools_item)

        def _parse_checked_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        checked_at = _parse_checked_at(d.pop("checked_at", UNSET))

        site_database = cls(
            available=available,
            size_mb=size_mb,
            tables=tables,
            phpmyadmin_sso_url=phpmyadmin_sso_url,
            filemanager_sso_url=filemanager_sso_url,
            web_ide_sso_url=web_ide_sso_url,
            reason=reason,
            reason_code=reason_code,
            tools=tools,
            checked_at=checked_at,
        )

        site_database.additional_properties = d
        return site_database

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
