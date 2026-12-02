from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_cdn_profile_last_check_outcome import SiteCdnProfileLastCheckOutcome

if TYPE_CHECKING:
    from ..models.site_cdn_profile_rule import SiteCdnProfileRule
    from ..models.site_cdn_profile_setting import SiteCdnProfileSetting


T = TypeVar("T", bound="SiteCdnProfile")


@_attrs_define
class SiteCdnProfile:
    """The recommended edge configuration for a site, the provider's live state, and the drift between them.

    Attributes:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        profile (str): Which recommended profile applies to this site, chosen by product line — `footprint_free` caches
            HTML aggressively, `mainstream` leaves that decision to the origin.
        settings_supported (bool): Whether this site's CDN can express the profile's zone settings.
        settings_shared_zone (bool): `true` when the site is served by a parent zone that other sites share (a preview
            address). Zone-level settings belong to that zone, not to this site: they are never written for it and are not
            compared, so `settings` is empty and none of them appears in `drifted`. The cache rules are still compared.
        cache_rules_supported (bool): Whether this site's CDN can express per-request cache rules. Separate from
            `settings_supported` because a provider may offer one and not the other.
        drifted (list[str]): Setting keys whose live value differs from the recommendation, plus `cache_rules` when a
            recommended rule is missing at the provider. Empty means the zone matches what we recommend.
        settings (list[SiteCdnProfileSetting]):
        rules (list[SiteCdnProfileRule]): The recommended rules, in evaluation order. Bypasses come first.
        managed (bool): Whether the customer has asked us to keep this profile applied. `false` — the default — means
            drift is reported and nothing is corrected without a person pressing the button. `true` means the `zinn-managed-
            cdn-profile` sweep re-applies it on a cadence. Set with `PATCH`.
        last_checked_at (datetime.datetime | None): When the automatic check last read this site's CDN settings at the
            provider. Every site is checked about every six hours, read only, whether or not `managed` is on. `null` until
            the first check.
        last_check_outcome (SiteCdnProfileLastCheckOutcome): What that check found. `in_step` matched; `drifted`
            differed and was left as found (not managed, or the account is not in good standing); `reapplied` differed and
            was put back because `managed` is on; `unknown` the provider could not be read, so nothing was judged;
            `zone_elsewhere` the CDN account we drive holds no zone for this site (it points at another account, or the zone
            is gone), so nothing was judged; `skipped_undrivable` the site has no CDN we can read. Empty until the first
            check.
        last_check_drift (list[str]): The keys that differed at that check (same vocabulary as `drifted`).
    """

    site_id: UUID
    profile: str
    settings_supported: bool
    settings_shared_zone: bool
    cache_rules_supported: bool
    drifted: list[str]
    settings: list[SiteCdnProfileSetting]
    rules: list[SiteCdnProfileRule]
    managed: bool
    last_checked_at: datetime.datetime | None
    last_check_outcome: SiteCdnProfileLastCheckOutcome
    last_check_drift: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        profile = self.profile

        settings_supported = self.settings_supported

        settings_shared_zone = self.settings_shared_zone

        cache_rules_supported = self.cache_rules_supported

        drifted = self.drifted

        settings = []
        for settings_item_data in self.settings:
            settings_item = settings_item_data.to_dict()
            settings.append(settings_item)

        rules = []
        for rules_item_data in self.rules:
            rules_item = rules_item_data.to_dict()
            rules.append(rules_item)

        managed = self.managed

        last_checked_at: None | str
        if isinstance(self.last_checked_at, datetime.datetime):
            last_checked_at = self.last_checked_at.isoformat()
        else:
            last_checked_at = self.last_checked_at

        last_check_outcome = self.last_check_outcome.value

        last_check_drift = self.last_check_drift

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "profile": profile,
                "settings_supported": settings_supported,
                "settings_shared_zone": settings_shared_zone,
                "cache_rules_supported": cache_rules_supported,
                "drifted": drifted,
                "settings": settings,
                "rules": rules,
                "managed": managed,
                "last_checked_at": last_checked_at,
                "last_check_outcome": last_check_outcome,
                "last_check_drift": last_check_drift,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_cdn_profile_rule import SiteCdnProfileRule  # noqa: PLC0415
        from ..models.site_cdn_profile_setting import SiteCdnProfileSetting  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        profile = d.pop("profile")

        settings_supported = d.pop("settings_supported")

        settings_shared_zone = d.pop("settings_shared_zone")

        cache_rules_supported = d.pop("cache_rules_supported")

        drifted = cast(list[str], d.pop("drifted"))

        settings = []
        _settings = d.pop("settings")
        for settings_item_data in _settings:
            settings_item = SiteCdnProfileSetting.from_dict(settings_item_data)

            settings.append(settings_item)

        rules = []
        _rules = d.pop("rules")
        for rules_item_data in _rules:
            rules_item = SiteCdnProfileRule.from_dict(rules_item_data)

            rules.append(rules_item)

        managed = d.pop("managed")

        def _parse_last_checked_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_checked_at = _parse_last_checked_at(d.pop("last_checked_at"))

        last_check_outcome = SiteCdnProfileLastCheckOutcome(d.pop("last_check_outcome"))

        last_check_drift = cast(list[str], d.pop("last_check_drift"))

        site_cdn_profile = cls(
            site_id=site_id,
            profile=profile,
            settings_supported=settings_supported,
            settings_shared_zone=settings_shared_zone,
            cache_rules_supported=cache_rules_supported,
            drifted=drifted,
            settings=settings,
            rules=rules,
            managed=managed,
            last_checked_at=last_checked_at,
            last_check_outcome=last_check_outcome,
            last_check_drift=last_check_drift,
        )

        site_cdn_profile.additional_properties = d
        return site_cdn_profile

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
