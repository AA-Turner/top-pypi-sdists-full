from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.site_protected_directory import SiteProtectedDirectory


T = TypeVar("T", bound="SiteProtection")


@_attrs_define
class SiteProtection:
    """Every protection control for one site, from one vendor conversation: the country rule, the address block list, the
    hotlink rules and the password-protected folders, each with the flag saying whether the package type permits it at
    all.

    The permission flags travel with the state so a screen never offers a control whose request is already known to be
    refused.

        Attributes:
            countries (list[str]): The countries in the rule, as ISO 3166-1 alpha-2 codes. Example: ['CN', 'RU'].
            countries_allow_only (bool): ⛔ `true` means `countries` is an **allow**-list: only those countries reach the
                site. Its own field rather than a mode string, because inverting it inverts who can reach the customer's site
                and a free-form word invites each consumer to re-derive that.
            blocked_addresses (list[str]): The blocked addresses and CIDR ranges, canonicalised — what is here is what is in
                force, not what was typed. Example: ['203.0.113.7'].
            visitor_blocking_permitted (bool): Whether the package type permits blocking visitors at all. One flag governs
                both lists.
            hotlink_configured (bool): Whether any hotlink rule exists. ⛔ `false` means *no rules have been set up* —
                **not** "protection is on with no allowed hosts", which would read as a site blocking everybody.
            hotlink_allow_direct (bool | None): Whether a request with no referrer is allowed through. **Null** when the
                vendor did not state it — distinct from `false`, because a toggle rendered from an unknown lies about the site's
                current state. Example: True.
            hotlink_allowed_hostnames (list[str]): The sites permitted to embed these files. Example: ['cdn.example.com'].
            hotlink_redirect_url (str): Where a refused request is sent instead, or `""` when it is simply refused.
            hotlink_extensions (list[str]): The file extensions the rule covers, normalised without a leading dot. Example:
                ['jpg', 'png'].
            hotlink_permitted (bool): Whether the package type includes hotlink protection.
            directories (list[SiteProtectedDirectory]): The password-protected folders. ⛔ Read from a vendor field that
                documents `null` as *"the request could not complete"* — the opposite of "nothing is protected" — so an
                unreadable answer is an error here and never an empty list. Rendering it empty would tell a customer their
                folder is public **and**, because the write replaces the whole set from that list, drop every existing
                protection on the next save.
            password_protection_permitted (bool): Whether the package type includes password-protected directories.
            malware_scan_permitted (bool): Whether the package type includes the vendor's malware scan — the capability
                behind `scanSite` on this deploy target.
            apply_pending (bool): `true` while a save of the address list, the country rule or the hotlink rules is still
                being written to the server. The fields above already show what was asked for; poll this read until it clears.
            apply_error (str): The last save the server refused, in its own sentence; empty when none.
    """

    countries: list[str]
    countries_allow_only: bool
    blocked_addresses: list[str]
    visitor_blocking_permitted: bool
    hotlink_configured: bool
    hotlink_allow_direct: bool | None
    hotlink_allowed_hostnames: list[str]
    hotlink_redirect_url: str
    hotlink_extensions: list[str]
    hotlink_permitted: bool
    directories: list[SiteProtectedDirectory]
    password_protection_permitted: bool
    malware_scan_permitted: bool
    apply_pending: bool
    apply_error: str

    def to_dict(self) -> dict[str, Any]:
        countries = self.countries

        countries_allow_only = self.countries_allow_only

        blocked_addresses = self.blocked_addresses

        visitor_blocking_permitted = self.visitor_blocking_permitted

        hotlink_configured = self.hotlink_configured

        hotlink_allow_direct: bool | None
        hotlink_allow_direct = self.hotlink_allow_direct

        hotlink_allowed_hostnames = self.hotlink_allowed_hostnames

        hotlink_redirect_url = self.hotlink_redirect_url

        hotlink_extensions = self.hotlink_extensions

        hotlink_permitted = self.hotlink_permitted

        directories = []
        for directories_item_data in self.directories:
            directories_item = directories_item_data.to_dict()
            directories.append(directories_item)

        password_protection_permitted = self.password_protection_permitted

        malware_scan_permitted = self.malware_scan_permitted

        apply_pending = self.apply_pending

        apply_error = self.apply_error

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "countries": countries,
                "countries_allow_only": countries_allow_only,
                "blocked_addresses": blocked_addresses,
                "visitor_blocking_permitted": visitor_blocking_permitted,
                "hotlink_configured": hotlink_configured,
                "hotlink_allow_direct": hotlink_allow_direct,
                "hotlink_allowed_hostnames": hotlink_allowed_hostnames,
                "hotlink_redirect_url": hotlink_redirect_url,
                "hotlink_extensions": hotlink_extensions,
                "hotlink_permitted": hotlink_permitted,
                "directories": directories,
                "password_protection_permitted": password_protection_permitted,
                "malware_scan_permitted": malware_scan_permitted,
                "apply_pending": apply_pending,
                "apply_error": apply_error,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_protected_directory import SiteProtectedDirectory  # noqa: PLC0415

        d = dict(src_dict)
        countries = cast(list[str], d.pop("countries"))

        countries_allow_only = d.pop("countries_allow_only")

        blocked_addresses = cast(list[str], d.pop("blocked_addresses"))

        visitor_blocking_permitted = d.pop("visitor_blocking_permitted")

        hotlink_configured = d.pop("hotlink_configured")

        def _parse_hotlink_allow_direct(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        hotlink_allow_direct = _parse_hotlink_allow_direct(d.pop("hotlink_allow_direct"))

        hotlink_allowed_hostnames = cast(list[str], d.pop("hotlink_allowed_hostnames"))

        hotlink_redirect_url = d.pop("hotlink_redirect_url")

        hotlink_extensions = cast(list[str], d.pop("hotlink_extensions"))

        hotlink_permitted = d.pop("hotlink_permitted")

        directories = []
        _directories = d.pop("directories")
        for directories_item_data in _directories:
            directories_item = SiteProtectedDirectory.from_dict(directories_item_data)

            directories.append(directories_item)

        password_protection_permitted = d.pop("password_protection_permitted")

        malware_scan_permitted = d.pop("malware_scan_permitted")

        apply_pending = d.pop("apply_pending")

        apply_error = d.pop("apply_error")

        site_protection = cls(
            countries=countries,
            countries_allow_only=countries_allow_only,
            blocked_addresses=blocked_addresses,
            visitor_blocking_permitted=visitor_blocking_permitted,
            hotlink_configured=hotlink_configured,
            hotlink_allow_direct=hotlink_allow_direct,
            hotlink_allowed_hostnames=hotlink_allowed_hostnames,
            hotlink_redirect_url=hotlink_redirect_url,
            hotlink_extensions=hotlink_extensions,
            hotlink_permitted=hotlink_permitted,
            directories=directories,
            password_protection_permitted=password_protection_permitted,
            malware_scan_permitted=malware_scan_permitted,
            apply_pending=apply_pending,
            apply_error=apply_error,
        )

        return site_protection
