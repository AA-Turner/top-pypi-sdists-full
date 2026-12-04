from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.cdn_ai_bot_mode import CdnAiBotMode
from ..models.cdn_crawler_protection_mode import CdnCrawlerProtectionMode
from ..models.cdn_min_tls_version import CdnMinTlsVersion
from ..models.cdn_security_level import CdnSecurityLevel
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteCdnSecurity")


@_attrs_define
class SiteCdnSecurity:
    """How hard the edge is on suspicious traffic, and how it treats AI crawlers.

    Attributes:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        supported (bool): Whether the CDN serving this site can express these settings at all. `false` for a provider
            with no equivalent vocabulary; the other fields then carry defaults and a client should render the controls
            disabled rather than hiding the screen. Example: True.
        protection_tier (str): The protection level this organisation's plan sells (`protection_tier`). Absent from a
            plan means the floor — every site with a CDN already has the provider's baseline protection whether or not
            anyone sold it, so this is never "none". Example: standard.
        bot_management_included (bool): Whether that tier reaches bot management — enabling `bot_fight_mode`, or setting
            `ai_bots_protection`/`crawler_protection` to `block` or `managed_challenge`. Derived server-side on purpose: a
            client comparing tier strings would be a second copy of the ladder's ordering, and it would drift the day a rung
            is added. When `false` a client should disable those controls **with the reason shown**, rather than let the
            customer click and collect a refusal.

            Turning a control off is always permitted, on every tier, so this must never disable the "off" direction.
            Example: False.
        security_level (CdnSecurityLevel): The provider's own security-level vocabulary, passed through. **Not ordered
            the way it reads** — `essentially_off` sits between `off` and `low` — so nothing may treat it as a scale.
            Example: medium.
        bot_fight_mode (bool): Challenge traffic the provider classifies as automated. Read from the provider's bot-
            management resource, not from a zone setting — the zone setting of that name does not exist. Example: False.
        ai_bots_protection (CdnAiBotMode): How the edge treats AI crawlers. `disabled` leaves them alone. This is the
            control on the screen most able to cost a site traffic, in either direction: blocking AI answer engines removes
            a site from their citations, and allowing them lets a site be quoted without a click. Example: disabled.
        crawler_protection (CdnCrawlerProtectionMode): Whether the edge challenges ordinary crawlers. **A two-value
            switch, not the four-mode AI-crawler vocabulary** — the provider answers `400` for `block`, `managed_challenge`
            and `allow` on this field, measured on a live zone 2026-09-15 (W43-131). It shared `CdnAiBotMode` until then, so
            the customer's CDN card offered two options the provider refuses outright.

            ⛔ Blocking here can remove a site from search results, which is why it is the one control on that card the UI
            argues against rather than merely labels. Example: disabled.
        always_use_https (bool): Redirect every plain-HTTP request to HTTPS at the edge. Example: True.
        automatic_https_rewrites (bool): Rewrite insecure sub-resource URLs in HTML to HTTPS where possible. Example:
            True.
        opportunistic_encryption (bool): Advertise HTTP/2 over TLS to clients that arrive over plain HTTP. Example:
            True.
        min_tls_version (CdnMinTlsVersion): The oldest TLS version the edge will negotiate. A string — `1.10` is not a
            version. Example: 1.2.
        unreadable (list[str] | Unset): Fields the CDN account's credential could not read, so their values here are
            defaults, not the zone's state. A client renders each listed control disabled and says it could not be read; the
            other fields are real. Empty when everything was read.
        flood_hold_until (datetime.datetime | None | Unset): s1014 L04. While the flood guard holds this site's zone in
            Under Attack, the earliest it may lift it (the hold restarts on every pass that still sees the flood); `null`
            when it holds nothing. Meanwhile `security_level` reads `under_attack` (the level in force, whatever the zone
            setting underneath says) and cannot be lowered (`409`) — a client renders the reason instead of the level
            control.
        under_attack_until (datetime.datetime | None | Unset): P6e-016. When the customer's TIMED Under Attack ends and
            the zone goes back to `under_attack_restore_level` by itself; `null` when no timer runs (never set, set "until I
            turn it off", or the zone is not under attack).
        under_attack_restore_level (str | Unset): P6e-016. The level a timed Under Attack gives back (the level the zone
            had before); empty when no timer runs.
    """

    site_id: UUID
    supported: bool
    protection_tier: str
    bot_management_included: bool
    security_level: CdnSecurityLevel
    bot_fight_mode: bool
    ai_bots_protection: CdnAiBotMode
    crawler_protection: CdnCrawlerProtectionMode
    always_use_https: bool
    automatic_https_rewrites: bool
    opportunistic_encryption: bool
    min_tls_version: CdnMinTlsVersion
    unreadable: list[str] | Unset = UNSET
    flood_hold_until: datetime.datetime | None | Unset = UNSET
    under_attack_until: datetime.datetime | None | Unset = UNSET
    under_attack_restore_level: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        supported = self.supported

        protection_tier = self.protection_tier

        bot_management_included = self.bot_management_included

        security_level = self.security_level.value

        bot_fight_mode = self.bot_fight_mode

        ai_bots_protection = self.ai_bots_protection.value

        crawler_protection = self.crawler_protection.value

        always_use_https = self.always_use_https

        automatic_https_rewrites = self.automatic_https_rewrites

        opportunistic_encryption = self.opportunistic_encryption

        min_tls_version = self.min_tls_version.value

        unreadable: list[str] | Unset = UNSET
        if not isinstance(self.unreadable, Unset):
            unreadable = self.unreadable

        flood_hold_until: None | str | Unset
        if isinstance(self.flood_hold_until, Unset):
            flood_hold_until = UNSET
        elif isinstance(self.flood_hold_until, datetime.datetime):
            flood_hold_until = self.flood_hold_until.isoformat()
        else:
            flood_hold_until = self.flood_hold_until

        under_attack_until: None | str | Unset
        if isinstance(self.under_attack_until, Unset):
            under_attack_until = UNSET
        elif isinstance(self.under_attack_until, datetime.datetime):
            under_attack_until = self.under_attack_until.isoformat()
        else:
            under_attack_until = self.under_attack_until

        under_attack_restore_level = self.under_attack_restore_level

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "supported": supported,
                "protection_tier": protection_tier,
                "bot_management_included": bot_management_included,
                "security_level": security_level,
                "bot_fight_mode": bot_fight_mode,
                "ai_bots_protection": ai_bots_protection,
                "crawler_protection": crawler_protection,
                "always_use_https": always_use_https,
                "automatic_https_rewrites": automatic_https_rewrites,
                "opportunistic_encryption": opportunistic_encryption,
                "min_tls_version": min_tls_version,
            }
        )
        if unreadable is not UNSET:
            field_dict["unreadable"] = unreadable
        if flood_hold_until is not UNSET:
            field_dict["flood_hold_until"] = flood_hold_until
        if under_attack_until is not UNSET:
            field_dict["under_attack_until"] = under_attack_until
        if under_attack_restore_level is not UNSET:
            field_dict["under_attack_restore_level"] = under_attack_restore_level

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        supported = d.pop("supported")

        protection_tier = d.pop("protection_tier")

        bot_management_included = d.pop("bot_management_included")

        security_level = CdnSecurityLevel(d.pop("security_level"))

        bot_fight_mode = d.pop("bot_fight_mode")

        ai_bots_protection = CdnAiBotMode(d.pop("ai_bots_protection"))

        crawler_protection = CdnCrawlerProtectionMode(d.pop("crawler_protection"))

        always_use_https = d.pop("always_use_https")

        automatic_https_rewrites = d.pop("automatic_https_rewrites")

        opportunistic_encryption = d.pop("opportunistic_encryption")

        min_tls_version = CdnMinTlsVersion(d.pop("min_tls_version"))

        unreadable = cast(list[str], d.pop("unreadable", UNSET))

        def _parse_flood_hold_until(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                flood_hold_until_type_0 = datetime.datetime.fromisoformat(data)

                return flood_hold_until_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        flood_hold_until = _parse_flood_hold_until(d.pop("flood_hold_until", UNSET))

        def _parse_under_attack_until(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                under_attack_until_type_0 = datetime.datetime.fromisoformat(data)

                return under_attack_until_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        under_attack_until = _parse_under_attack_until(d.pop("under_attack_until", UNSET))

        under_attack_restore_level = d.pop("under_attack_restore_level", UNSET)

        site_cdn_security = cls(
            site_id=site_id,
            supported=supported,
            protection_tier=protection_tier,
            bot_management_included=bot_management_included,
            security_level=security_level,
            bot_fight_mode=bot_fight_mode,
            ai_bots_protection=ai_bots_protection,
            crawler_protection=crawler_protection,
            always_use_https=always_use_https,
            automatic_https_rewrites=automatic_https_rewrites,
            opportunistic_encryption=opportunistic_encryption,
            min_tls_version=min_tls_version,
            unreadable=unreadable,
            flood_hold_until=flood_hold_until,
            under_attack_until=under_attack_until,
            under_attack_restore_level=under_attack_restore_level,
        )

        site_cdn_security.additional_properties = d
        return site_cdn_security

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
