from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.cdn_ai_bot_mode import CdnAiBotMode
from ..models.cdn_crawler_protection_mode import CdnCrawlerProtectionMode
from ..models.cdn_min_tls_version import CdnMinTlsVersion
from ..models.cdn_security_level import CdnSecurityLevel
from ..models.site_cdn_security_update_under_attack_hours_type_1 import SiteCdnSecurityUpdateUnderAttackHoursType1
from ..models.site_cdn_security_update_under_attack_hours_type_2_type_1 import (
    SiteCdnSecurityUpdateUnderAttackHoursType2Type1,
)
from ..models.site_cdn_security_update_under_attack_hours_type_3_type_1 import (
    SiteCdnSecurityUpdateUnderAttackHoursType3Type1,
)
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteCdnSecurityUpdate")


@_attrs_define
class SiteCdnSecurityUpdate:
    """A partial update. Every field is optional and an absent field is left alone, never reset — a client written before a
    control existed must not switch it off on save.

        Attributes:
            security_level (CdnSecurityLevel | Unset): The provider's own security-level vocabulary, passed through. **Not
                ordered the way it reads** — `essentially_off` sits between `off` and `low` — so nothing may treat it as a
                scale. Example: medium.
            bot_fight_mode (bool | Unset):
            ai_bots_protection (CdnAiBotMode | Unset): How the edge treats AI crawlers. `disabled` leaves them alone. This
                is the control on the screen most able to cost a site traffic, in either direction: blocking AI answer engines
                removes a site from their citations, and allowing them lets a site be quoted without a click. Example: disabled.
            crawler_protection (CdnCrawlerProtectionMode | Unset): Whether the edge challenges ordinary crawlers. **A two-
                value switch, not the four-mode AI-crawler vocabulary** — the provider answers `400` for `block`,
                `managed_challenge` and `allow` on this field, measured on a live zone 2026-09-15 (W43-131). It shared
                `CdnAiBotMode` until then, so the customer's CDN card offered two options the provider refuses outright.

                ⛔ Blocking here can remove a site from search results, which is why it is the one control on that card the UI
                argues against rather than merely labels. Example: disabled.
            always_use_https (bool | Unset):
            automatic_https_rewrites (bool | Unset):
            opportunistic_encryption (bool | Unset):
            min_tls_version (CdnMinTlsVersion | Unset): The oldest TLS version the edge will negotiate. A string — `1.10` is
                not a version. Example: 1.2.
            under_attack_hours (None | SiteCdnSecurityUpdateUnderAttackHoursType1 |
                SiteCdnSecurityUpdateUnderAttackHoursType2Type1 | SiteCdnSecurityUpdateUnderAttackHoursType3Type1 | Unset):
                P6e-016 (V1 parity, "on for 24 h"). With `security_level: under_attack` only (`422` otherwise): switch it back
                to the previous level by itself after this many hours. Absent or `null` = until the customer turns it off. Any
                later level change cancels the timer.
    """

    security_level: CdnSecurityLevel | Unset = UNSET
    bot_fight_mode: bool | Unset = UNSET
    ai_bots_protection: CdnAiBotMode | Unset = UNSET
    crawler_protection: CdnCrawlerProtectionMode | Unset = UNSET
    always_use_https: bool | Unset = UNSET
    automatic_https_rewrites: bool | Unset = UNSET
    opportunistic_encryption: bool | Unset = UNSET
    min_tls_version: CdnMinTlsVersion | Unset = UNSET
    under_attack_hours: (
        None
        | SiteCdnSecurityUpdateUnderAttackHoursType1
        | SiteCdnSecurityUpdateUnderAttackHoursType2Type1
        | SiteCdnSecurityUpdateUnderAttackHoursType3Type1
        | Unset
    ) = UNSET

    def to_dict(self) -> dict[str, Any]:
        security_level: str | Unset = UNSET
        if not isinstance(self.security_level, Unset):
            security_level = self.security_level.value

        bot_fight_mode = self.bot_fight_mode

        ai_bots_protection: str | Unset = UNSET
        if not isinstance(self.ai_bots_protection, Unset):
            ai_bots_protection = self.ai_bots_protection.value

        crawler_protection: str | Unset = UNSET
        if not isinstance(self.crawler_protection, Unset):
            crawler_protection = self.crawler_protection.value

        always_use_https = self.always_use_https

        automatic_https_rewrites = self.automatic_https_rewrites

        opportunistic_encryption = self.opportunistic_encryption

        min_tls_version: str | Unset = UNSET
        if not isinstance(self.min_tls_version, Unset):
            min_tls_version = self.min_tls_version.value

        under_attack_hours: int | None | Unset
        if isinstance(self.under_attack_hours, Unset):
            under_attack_hours = UNSET
        elif isinstance(self.under_attack_hours, SiteCdnSecurityUpdateUnderAttackHoursType1):
            under_attack_hours = self.under_attack_hours.value
        elif isinstance(self.under_attack_hours, SiteCdnSecurityUpdateUnderAttackHoursType2Type1):
            under_attack_hours = self.under_attack_hours.value
        elif isinstance(self.under_attack_hours, SiteCdnSecurityUpdateUnderAttackHoursType3Type1):
            under_attack_hours = self.under_attack_hours.value
        else:
            under_attack_hours = self.under_attack_hours

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if security_level is not UNSET:
            field_dict["security_level"] = security_level
        if bot_fight_mode is not UNSET:
            field_dict["bot_fight_mode"] = bot_fight_mode
        if ai_bots_protection is not UNSET:
            field_dict["ai_bots_protection"] = ai_bots_protection
        if crawler_protection is not UNSET:
            field_dict["crawler_protection"] = crawler_protection
        if always_use_https is not UNSET:
            field_dict["always_use_https"] = always_use_https
        if automatic_https_rewrites is not UNSET:
            field_dict["automatic_https_rewrites"] = automatic_https_rewrites
        if opportunistic_encryption is not UNSET:
            field_dict["opportunistic_encryption"] = opportunistic_encryption
        if min_tls_version is not UNSET:
            field_dict["min_tls_version"] = min_tls_version
        if under_attack_hours is not UNSET:
            field_dict["under_attack_hours"] = under_attack_hours

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _security_level = d.pop("security_level", UNSET)
        security_level: CdnSecurityLevel | Unset
        if isinstance(_security_level, Unset):
            security_level = UNSET
        else:
            security_level = CdnSecurityLevel(_security_level)

        bot_fight_mode = d.pop("bot_fight_mode", UNSET)

        _ai_bots_protection = d.pop("ai_bots_protection", UNSET)
        ai_bots_protection: CdnAiBotMode | Unset
        if isinstance(_ai_bots_protection, Unset):
            ai_bots_protection = UNSET
        else:
            ai_bots_protection = CdnAiBotMode(_ai_bots_protection)

        _crawler_protection = d.pop("crawler_protection", UNSET)
        crawler_protection: CdnCrawlerProtectionMode | Unset
        if isinstance(_crawler_protection, Unset):
            crawler_protection = UNSET
        else:
            crawler_protection = CdnCrawlerProtectionMode(_crawler_protection)

        always_use_https = d.pop("always_use_https", UNSET)

        automatic_https_rewrites = d.pop("automatic_https_rewrites", UNSET)

        opportunistic_encryption = d.pop("opportunistic_encryption", UNSET)

        _min_tls_version = d.pop("min_tls_version", UNSET)
        min_tls_version: CdnMinTlsVersion | Unset
        if isinstance(_min_tls_version, Unset):
            min_tls_version = UNSET
        else:
            min_tls_version = CdnMinTlsVersion(_min_tls_version)

        def _parse_under_attack_hours(
            data: object,
        ) -> (
            None
            | SiteCdnSecurityUpdateUnderAttackHoursType1
            | SiteCdnSecurityUpdateUnderAttackHoursType2Type1
            | SiteCdnSecurityUpdateUnderAttackHoursType3Type1
            | Unset
        ):
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, int):
                    raise TypeError()
                under_attack_hours_type_1 = SiteCdnSecurityUpdateUnderAttackHoursType1(data)

                return under_attack_hours_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, int):
                    raise TypeError()
                under_attack_hours_type_2_type_1 = SiteCdnSecurityUpdateUnderAttackHoursType2Type1(data)

                return under_attack_hours_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, int):
                    raise TypeError()
                under_attack_hours_type_3_type_1 = SiteCdnSecurityUpdateUnderAttackHoursType3Type1(data)

                return under_attack_hours_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                None
                | SiteCdnSecurityUpdateUnderAttackHoursType1
                | SiteCdnSecurityUpdateUnderAttackHoursType2Type1
                | SiteCdnSecurityUpdateUnderAttackHoursType3Type1
                | Unset,
                data,
            )

        under_attack_hours = _parse_under_attack_hours(d.pop("under_attack_hours", UNSET))

        site_cdn_security_update = cls(
            security_level=security_level,
            bot_fight_mode=bot_fight_mode,
            ai_bots_protection=ai_bots_protection,
            crawler_protection=crawler_protection,
            always_use_https=always_use_https,
            automatic_https_rewrites=automatic_https_rewrites,
            opportunistic_encryption=opportunistic_encryption,
            min_tls_version=min_tls_version,
            under_attack_hours=under_attack_hours,
        )

        return site_cdn_security_update
