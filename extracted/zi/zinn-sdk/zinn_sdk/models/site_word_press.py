from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.site_word_press_unavailable_reason import SiteWordPressUnavailableReason
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_word_press_capabilities import SiteWordPressCapabilities


T = TypeVar("T", bound="SiteWordPress")


@_attrs_define
class SiteWordPress:
    """The WordPress install on a site's vendor hosting package, and what its package type permits us to change.

    Attributes:
        installed (bool): Whether WordPress is on the package at all.
        version (str): The installed version, or `""` when the vendor did not state one. Example: 6.8.2.
        is_latest (bool | None): ⛔ **Tri-state.** Null means the vendor did not say, which is **not** "out of date":
            rendering an unknown as out of date invites a customer to run a core update on a live site for nothing. Example:
            True.
        is_multisite (bool): Whether the install is a WordPress network.
        update_available (bool): The flag a screen should act on. Derived from the vendor's update object being non-
            empty rather than from a comparison between two version strings nobody parsed — ⛔ `{}` is how this platform says
            *"no update"*, and it is falsy, so the presence of the key is not the signal.
        update_version (str): The version waiting, or `""` when the install is current. Example: 6.8.3.
        site_url (str): The URL WordPress believes it is served from. Example: https://example.com.
        wizard_required (bool): Whether the install has never been through WordPress's own setup wizard — a half-
            installed site, not a broken one.
        unavailable_reason (SiteWordPressUnavailableReason): ⛔ **Read this before rendering `installed`.** Empty means
            `installed` is authoritative. Non-empty means it is **not**: the probe failed and we could not determine the
            answer, so a client MUST NOT say "WordPress is not installed".

            `installed` alone answers a three-way question with a boolean — there is no WordPress; there is one that cannot
            bootstrap; the probe could not run — and reporting the first for all three told a customer with a broken
            database that they had no site, whose obvious remedy would have installed one **over their own content**.

            Values: `database` (WordPress cannot reach its database), `config` (`wp-config.php` is missing, unparseable, or
            fatals), `unreadable` (the probe failed in a way we do not recognise — deliberately the fallback, so that a
            reworded vendor message degrades to "we could not read this" rather than silently resuming the claim that the
            site does not exist). Always `""` on vendors that answer the question directly rather than by probing.

            ⛔ `not-routed` is **not one of the three above and must not be rendered like them**. The other three all mean
            *something is wrong with this site*; this one means *this hosting package does not carry the WordPress family at
            all* — the vendor answers 404 for `wordpressVersion`, `wordpressIsInstalled` and `wordpressPlugins` alike, which
            is a fact about the package, not a fault on the site. Folded into `unreadable` it was rendered as **"WordPress
            is installed but is not responding … contact support"**, so a customer whose site was serving perfectly well was
            told it was broken, and two lanes went looking for an outage that did not exist. Render it as a neutral notice,
            exactly as a `404` on this resource is rendered. Example: database.
        capabilities (SiteWordPressCapabilities): Which of the eleven WordPress operations this package type permits,
            keyed by our **stable machine identifiers** — never a vendor string and never display text, so they are usable
            as i18n key suffixes (§2.7). One read gates eleven buttons, so a customer never learns their plan's shape by
            pressing one and reading a refusal. A map rather than eleven fields because a twelfth capability then costs a
            catalogue entry rather than a change to this shape, the SDK and every client that parses it. Example:
            {'wp_plugins': True, 'wp_themes': True, 'wp_users': True, 'wp_admin_users': True, 'wp_search_replace': True,
            'wp_site_settings': True, 'wp_staging': True, 'wp_updates': True, 'wp_checksum': True, 'wp_database': True,
            'platform_reinstall': False}.
        restore_point (None | Unset | UUID): P3-066: on the response to a manual update only, the id of the backup taken
            just before it (one point covers a burst of updates made within 15 minutes, so "update all" restores to the site
            before the first). `POST /v1/sites/{siteId}/backups/restore` with this id is "Undo this update". `null` where
            the platform cannot take one. Never set on a plain read.
    """

    installed: bool
    version: str
    is_latest: bool | None
    is_multisite: bool
    update_available: bool
    update_version: str
    site_url: str
    wizard_required: bool
    unavailable_reason: SiteWordPressUnavailableReason
    capabilities: SiteWordPressCapabilities
    restore_point: None | Unset | UUID = UNSET

    def to_dict(self) -> dict[str, Any]:
        installed = self.installed

        version = self.version

        is_latest: bool | None
        is_latest = self.is_latest

        is_multisite = self.is_multisite

        update_available = self.update_available

        update_version = self.update_version

        site_url = self.site_url

        wizard_required = self.wizard_required

        unavailable_reason = self.unavailable_reason.value

        capabilities = self.capabilities.to_dict()

        restore_point: None | str | Unset
        if isinstance(self.restore_point, Unset):
            restore_point = UNSET
        elif isinstance(self.restore_point, UUID):
            restore_point = str(self.restore_point)
        else:
            restore_point = self.restore_point

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "installed": installed,
                "version": version,
                "is_latest": is_latest,
                "is_multisite": is_multisite,
                "update_available": update_available,
                "update_version": update_version,
                "site_url": site_url,
                "wizard_required": wizard_required,
                "unavailable_reason": unavailable_reason,
                "capabilities": capabilities,
            }
        )
        if restore_point is not UNSET:
            field_dict["restore_point"] = restore_point

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_word_press_capabilities import SiteWordPressCapabilities  # noqa: PLC0415

        d = dict(src_dict)
        installed = d.pop("installed")

        version = d.pop("version")

        def _parse_is_latest(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        is_latest = _parse_is_latest(d.pop("is_latest"))

        is_multisite = d.pop("is_multisite")

        update_available = d.pop("update_available")

        update_version = d.pop("update_version")

        site_url = d.pop("site_url")

        wizard_required = d.pop("wizard_required")

        unavailable_reason = SiteWordPressUnavailableReason(d.pop("unavailable_reason"))

        capabilities = SiteWordPressCapabilities.from_dict(d.pop("capabilities"))

        def _parse_restore_point(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                restore_point_type_0 = UUID(data)

                return restore_point_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        restore_point = _parse_restore_point(d.pop("restore_point", UNSET))

        site_word_press = cls(
            installed=installed,
            version=version,
            is_latest=is_latest,
            is_multisite=is_multisite,
            update_available=update_available,
            update_version=update_version,
            site_url=site_url,
            wizard_required=wizard_required,
            unavailable_reason=unavailable_reason,
            capabilities=capabilities,
            restore_point=restore_point,
        )

        return site_word_press
