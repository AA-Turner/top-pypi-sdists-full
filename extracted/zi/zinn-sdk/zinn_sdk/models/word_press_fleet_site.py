from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.word_press_fleet_site_quarantine import WordPressFleetSiteQuarantine
from ..models.word_press_fleet_site_ssl import WordPressFleetSiteSsl
from ..models.word_press_probe_error_code import WordPressProbeErrorCode
from ..models.word_press_reachability import WordPressReachability
from ..models.word_press_update_state import WordPressUpdateState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.word_press_adopted_install_summary import WordPressAdoptedInstallSummary
    from ..models.word_press_allowance import WordPressAllowance
    from ..models.word_press_fleet_site_capabilities import WordPressFleetSiteCapabilities
    from ..models.word_press_fleet_site_site_mode_type_0 import WordPressFleetSiteSiteModeType0
    from ..models.word_press_site_label import WordPressSiteLabel
    from ..models.word_press_snapshot import WordPressSnapshot


T = TypeVar("T", bound="WordPressFleetSite")


@_attrs_define
class WordPressFleetSite:
    """One WordPress site as the fleet manager lists it. Assembled from stored rows.

    Attributes:
        site_id (UUID):
        name (str):
        primary_domain (str):
        stack_type (str): `wordpress` or `woocommerce` — a shop IS a WordPress site.
        product_line (str):
        deploy_target (str):
        status (str):
        php_version (str):
        quarantine (WordPressFleetSiteQuarantine): Why the manager has this site QUARANTINED, or `""` when it does not.
            `malware` = a completed scan still holds live findings (a clean did not finish); `wordpress_config` /
            `wordpress_database` = WordPress is there and cannot start (its wp-config.php, or its database). Derived on
            read, so it clears on the fix. A quarantined site is skipped by WordPress-changing bulk jobs (`quarantined`). It
            never blocks visitors by itself.
        ssl (WordPressFleetSiteSsl): The site's HTTPS state, as `GET /v1/sites/{siteId}/certificate` reads it. `active`
            = an issued certificate covers the site's name (its own or the shared one); `pending` / `failed` = the latest
            attempt when nothing covers it; `none` = nothing has been attempted.
        plan_name (str): The plan a customer would recognise, or `""`. Never an id.
        site_url (str):
        admin_url (str):
        update_state (WordPressUpdateState): ⛔⛔ **`unknown` is a real member and must never be rendered as `current`.**
            *"We have not looked"* and *"you are up to date"* are different statements, and a manager that collapses them
            tells somebody their unpatched estate is fine. It covers two cases: nothing has ever been collected for the
            site, and the platform declined to say whether core is latest.

            `core` outranks `components` when both are waiting — core carries the security fixes. `not_installed` is a
            WordPress site with no WordPress on it: a half-finished provision or a wiped document root, which is actionable
            and is not "no updates".
        reachability (WordPressReachability): What a **visitor** gets from the site's own homepage, from a cache-busted
            request.

            ⛔⛔ This is the only field on this surface measured over the path a human actually uses. Every other figure comes
            from wp-cli (our own boxes, over SSH) or the vendor API, and on 2026-08-15 a production site answered every one
            of those with real plugins, real users and a clean checksum while its homepage returned **500 with an empty
            body** — the stale CDN copy being the only thing keeping it up. `unknown` means nobody has probed it, which is
            not `ok`. `maintenance` is a `503` that is the customer's own maintenance or coming-soon page (the
            `maintenance_on` health finding): the site is answering with the state its owner chose, so it is never counted
            as not answering.
        http_status (int | None):
        http_error_code (WordPressProbeErrorCode): Why the homepage request did not complete, blank when it did
            (whatever the status). A code rather than a sentence, because a sentence composed in the engine is English for
            ever and this one is rendered on a customer's screen — and because these are four different fixes on four
            different days: an expired certificate, a domain that does not resolve, nothing listening, and a server that
            never answered.
        http_checked_at (datetime.datetime | None):
        can_install (bool): Whether software can be installed on this site's platform at all. ⛔ `false` for every
            managed hosting site — this platform exposes no shell and no install endpoint across its API — so a client greys
            install actions on those rows rather than letting a customer select twelve sites and read six refusals
            afterwards.
        capabilities (WordPressFleetSiteCapabilities): What this site's platform permits, as of the last collection.
        disk (WordPressAllowance): One countable resource. ⛔ **Three states, not two.** `limit: null, unlimited: false`
            is *no ceiling is stated*; `unlimited: true` is *the plan sells this as unlimited*, which is what the platform's
            `INF` and the catalogue's `-1` both mean; a number is a number. `used: null` is *nobody has measured*, which is
            not zero.

            ⛔ A client must draw a meter **only** when `limit` is a number. A bar with no ceiling is either always empty or
            always full, and both are lies.
        bandwidth (WordPressAllowance): One countable resource. ⛔ **Three states, not two.** `limit: null, unlimited:
            false` is *no ceiling is stated*; `unlimited: true` is *the plan sells this as unlimited*, which is what the
            platform's `INF` and the catalogue's `-1` both mean; a number is a number. `used: null` is *nobody has
            measured*, which is not zero.

            ⛔ A client must draw a meter **only** when `limit` is a number. A bar with no ceiling is either always empty or
            always full, and both are lies.
        snapshot (None | WordPressSnapshot): ⛔ **Null means nobody has ever collected this site.** A client renders that
            as *"not checked yet"* with a refresh action — never as zeroes, which read as "you are up to date".
        thumbnail_url (str): A presigned, short-lived (minutes) URL of the site's newest real-browser picture of its
            home page, or `""` when none is held — a site the public cannot reach has no picture. Minted per read; never
            store it.
        groups (list[WordPressSiteLabel]): The site's site groups, shown as labels in the WordPress Manager. Labels ARE
            site groups: managed on `/v1/site-groups`, never a second tagging system. Sorted by name. A group only counts
            while the site belongs to the group's organisation (a transferred site does not carry the sender's labels).
        site_mode (None | Unset | WordPressFleetSiteSiteModeType0): The site is showing its coming-soon or maintenance
            page. `null` when live.
        preview_only (bool | Unset): True while the site answers only on a platform preview hostname; the dashboard then
            offers "Connect your domain". The same predicate as `Site.preview_only`.
        adopted_installs (list[WordPressAdoptedInstallSummary] | Unset): The WordPress copies in this site's sub-folders
            that are managed here, by path. Empty for most sites. Manage them with `scanWordPressInstalls`,
            `adoptWordPressInstall` and `detachWordPressInstall`.
    """

    site_id: UUID
    name: str
    primary_domain: str
    stack_type: str
    product_line: str
    deploy_target: str
    status: str
    php_version: str
    quarantine: WordPressFleetSiteQuarantine
    ssl: WordPressFleetSiteSsl
    plan_name: str
    site_url: str
    admin_url: str
    update_state: WordPressUpdateState
    reachability: WordPressReachability
    http_status: int | None
    http_error_code: WordPressProbeErrorCode
    http_checked_at: datetime.datetime | None
    can_install: bool
    capabilities: WordPressFleetSiteCapabilities
    disk: WordPressAllowance
    bandwidth: WordPressAllowance
    snapshot: None | WordPressSnapshot
    thumbnail_url: str
    groups: list[WordPressSiteLabel]
    site_mode: None | Unset | WordPressFleetSiteSiteModeType0 = UNSET
    preview_only: bool | Unset = UNSET
    adopted_installs: list[WordPressAdoptedInstallSummary] | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        from ..models.word_press_fleet_site_site_mode_type_0 import WordPressFleetSiteSiteModeType0  # noqa: PLC0415
        from ..models.word_press_snapshot import WordPressSnapshot  # noqa: PLC0415

        site_id = str(self.site_id)

        name = self.name

        primary_domain = self.primary_domain

        stack_type = self.stack_type

        product_line = self.product_line

        deploy_target = self.deploy_target

        status = self.status

        php_version = self.php_version

        quarantine = self.quarantine.value

        ssl = self.ssl.value

        plan_name = self.plan_name

        site_url = self.site_url

        admin_url = self.admin_url

        update_state = self.update_state.value

        reachability = self.reachability.value

        http_status: int | None
        http_status = self.http_status

        http_error_code = self.http_error_code.value

        http_checked_at: None | str
        if isinstance(self.http_checked_at, datetime.datetime):
            http_checked_at = self.http_checked_at.isoformat()
        else:
            http_checked_at = self.http_checked_at

        can_install = self.can_install

        capabilities = self.capabilities.to_dict()

        disk = self.disk.to_dict()

        bandwidth = self.bandwidth.to_dict()

        snapshot: dict[str, Any] | None
        if isinstance(self.snapshot, WordPressSnapshot):
            snapshot = self.snapshot.to_dict()
        else:
            snapshot = self.snapshot

        thumbnail_url = self.thumbnail_url

        groups = []
        for groups_item_data in self.groups:
            groups_item = groups_item_data.to_dict()
            groups.append(groups_item)

        site_mode: dict[str, Any] | None | Unset
        if isinstance(self.site_mode, Unset):
            site_mode = UNSET
        elif isinstance(self.site_mode, WordPressFleetSiteSiteModeType0):
            site_mode = self.site_mode.to_dict()
        else:
            site_mode = self.site_mode

        preview_only = self.preview_only

        adopted_installs: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.adopted_installs, Unset):
            adopted_installs = []
            for adopted_installs_item_data in self.adopted_installs:
                adopted_installs_item = adopted_installs_item_data.to_dict()
                adopted_installs.append(adopted_installs_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "site_id": site_id,
                "name": name,
                "primary_domain": primary_domain,
                "stack_type": stack_type,
                "product_line": product_line,
                "deploy_target": deploy_target,
                "status": status,
                "php_version": php_version,
                "quarantine": quarantine,
                "ssl": ssl,
                "plan_name": plan_name,
                "site_url": site_url,
                "admin_url": admin_url,
                "update_state": update_state,
                "reachability": reachability,
                "http_status": http_status,
                "http_error_code": http_error_code,
                "http_checked_at": http_checked_at,
                "can_install": can_install,
                "capabilities": capabilities,
                "disk": disk,
                "bandwidth": bandwidth,
                "snapshot": snapshot,
                "thumbnail_url": thumbnail_url,
                "groups": groups,
            }
        )
        if site_mode is not UNSET:
            field_dict["site_mode"] = site_mode
        if preview_only is not UNSET:
            field_dict["preview_only"] = preview_only
        if adopted_installs is not UNSET:
            field_dict["adopted_installs"] = adopted_installs

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.word_press_adopted_install_summary import WordPressAdoptedInstallSummary  # noqa: PLC0415
        from ..models.word_press_allowance import WordPressAllowance  # noqa: PLC0415
        from ..models.word_press_fleet_site_capabilities import WordPressFleetSiteCapabilities  # noqa: PLC0415
        from ..models.word_press_fleet_site_site_mode_type_0 import WordPressFleetSiteSiteModeType0  # noqa: PLC0415
        from ..models.word_press_site_label import WordPressSiteLabel  # noqa: PLC0415
        from ..models.word_press_snapshot import WordPressSnapshot  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        name = d.pop("name")

        primary_domain = d.pop("primary_domain")

        stack_type = d.pop("stack_type")

        product_line = d.pop("product_line")

        deploy_target = d.pop("deploy_target")

        status = d.pop("status")

        php_version = d.pop("php_version")

        quarantine = WordPressFleetSiteQuarantine(d.pop("quarantine"))

        ssl = WordPressFleetSiteSsl(d.pop("ssl"))

        plan_name = d.pop("plan_name")

        site_url = d.pop("site_url")

        admin_url = d.pop("admin_url")

        update_state = WordPressUpdateState(d.pop("update_state"))

        reachability = WordPressReachability(d.pop("reachability"))

        def _parse_http_status(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        http_status = _parse_http_status(d.pop("http_status"))

        http_error_code = WordPressProbeErrorCode(d.pop("http_error_code"))

        def _parse_http_checked_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                http_checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return http_checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        http_checked_at = _parse_http_checked_at(d.pop("http_checked_at"))

        can_install = d.pop("can_install")

        capabilities = WordPressFleetSiteCapabilities.from_dict(d.pop("capabilities"))

        disk = WordPressAllowance.from_dict(d.pop("disk"))

        bandwidth = WordPressAllowance.from_dict(d.pop("bandwidth"))

        def _parse_snapshot(data: object) -> None | WordPressSnapshot:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                snapshot_type_1 = WordPressSnapshot.from_dict(data)

                return snapshot_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | WordPressSnapshot, data)

        snapshot = _parse_snapshot(d.pop("snapshot"))

        thumbnail_url = d.pop("thumbnail_url")

        groups = []
        _groups = d.pop("groups")
        for groups_item_data in _groups:
            groups_item = WordPressSiteLabel.from_dict(groups_item_data)

            groups.append(groups_item)

        def _parse_site_mode(data: object) -> None | Unset | WordPressFleetSiteSiteModeType0:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                site_mode_type_0 = WordPressFleetSiteSiteModeType0.from_dict(data)

                return site_mode_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | WordPressFleetSiteSiteModeType0, data)

        site_mode = _parse_site_mode(d.pop("site_mode", UNSET))

        preview_only = d.pop("preview_only", UNSET)

        _adopted_installs = d.pop("adopted_installs", UNSET)
        adopted_installs: list[WordPressAdoptedInstallSummary] | Unset = UNSET
        if _adopted_installs is not UNSET:
            adopted_installs = []
            for adopted_installs_item_data in _adopted_installs:
                adopted_installs_item = WordPressAdoptedInstallSummary.from_dict(adopted_installs_item_data)

                adopted_installs.append(adopted_installs_item)

        word_press_fleet_site = cls(
            site_id=site_id,
            name=name,
            primary_domain=primary_domain,
            stack_type=stack_type,
            product_line=product_line,
            deploy_target=deploy_target,
            status=status,
            php_version=php_version,
            quarantine=quarantine,
            ssl=ssl,
            plan_name=plan_name,
            site_url=site_url,
            admin_url=admin_url,
            update_state=update_state,
            reachability=reachability,
            http_status=http_status,
            http_error_code=http_error_code,
            http_checked_at=http_checked_at,
            can_install=can_install,
            capabilities=capabilities,
            disk=disk,
            bandwidth=bandwidth,
            snapshot=snapshot,
            thumbnail_url=thumbnail_url,
            groups=groups,
            site_mode=site_mode,
            preview_only=preview_only,
            adopted_installs=adopted_installs,
        )

        return word_press_fleet_site
