from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.cdn_cache_level_reported import CdnCacheLevelReported
from ..models.cdn_ssl_mode import CdnSslMode
from ..models.site_cdn_settings_edge_cache_ttl import SiteCdnSettingsEdgeCacheTtl
from ..models.site_cdn_settings_min_tls_version import SiteCdnSettingsMinTlsVersion
from ..models.site_cdn_settings_price_class import SiteCdnSettingsPriceClass
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_cdn_settings_supported_values import SiteCdnSettingsSupportedValues


T = TypeVar("T", bound="SiteCdnSettings")


@_attrs_define
class SiteCdnSettings:
    """The edge behaviour a customer controls for their own zone.

    Attributes:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        supported (bool): Whether the CDN serving this site can express these settings at all. `false` for a pull-zone
            provider with no equivalent vocabulary; the other fields then carry defaults and a client should render the
            controls disabled rather than hiding the screen. Example: True.
        supported_values (SiteCdnSettingsSupportedValues): For an **enumerated** supported field, which values this
            provider can be set to. A field absent from this map takes every value in its own vocabulary — the common case,
            so the payload is about the exceptions.

            ⛔ Per FIELD was still not fine-grained enough, and the gap arrived as an error on the customer's save button.
            `cache_level` is `basic | simplified | aggressive`, while Bunny's and KeyCDN's controls are booleans, and
            CDN77's and Gcore's third state is a named parameter list rather than `basic`. So four of five providers take
            two of the three values, and a client must grey out the option rather than offering it and failing the save.

            ⚠️ It narrows **writes only**. `cache_level` may be reported as `by_parameters`, which appears in no provider's
            list here by construction, so a client validating the CURRENT value against this map would reject two adapters'
            honest answer.

            ⛔ Only enumerated fields appear. A boolean cannot be narrowed — a provider that cannot express one belongs
            outside `supported_fields`, not here with an empty list, which would render a control with no options. Example:
            {'cache_level': ['simplified', 'aggressive']}.
        cache_level (CdnCacheLevelReported): What a provider may REPORT for `cache_level` — the writable vocabulary plus
            the read-only states. `by_parameters` means the edge caches by a **named list of query parameters** configured
            directly at the provider (CDN77's `query_string.ignore_type = list`, Gcore's
            `query_params_whitelist`/`blacklist`).

            ⛔ It is reported and **never writable**, which is why this is a separate schema from `CdnCacheLevel` rather than
            three more values on it. This platform does not manage that parameter list and does not show it, so offering it
            as a choice would promise a control we cannot honour, and writing one of the other levels over it would silently
            discard an operator's configuration. `PUT` answers `422` for it, and it appears in no provider's
            `supported_values` by construction.

            `provider_default` means the provider reports **no** query-string option at all — nobody has set one, so the
            provider's own built-in default applies (Gcore answers `"ignoreQueryString": null`). It is deliberately not
            reported as `aggressive` or any other level: the platform has not measured that default and does not invent one.
            It is read-only for the same reason as `by_parameters`; choosing a writable level replaces it.

            ⭐ A client renders the current value even when it is not selectable — as a disabled option — rather than showing
            a control whose value is missing from its own list. Example: simplified.
        development_mode (bool): Bypass the cache entirely so edits are visible immediately. The provider expires this
            automatically — see `development_mode_seconds_remaining`. Example: False.
        development_mode_seconds_remaining (int): Seconds until the provider switches development mode off again, as
            reported by the provider rather than derived from when we set it. `0` when it is off. It is a countdown and not
            a timestamp because that is the shape the provider returns; rendering "expires in 2h 45m" from it needs no clock
            of ours. Example: 0.
        always_online (bool): Serve an archived copy of the page when the origin is unreachable. Example: False.
        ssl_mode (CdnSslMode): The TLS leg between the edge and the origin. Cloudflare's `flexible` is deliberately
            absent — it leaves that leg in plaintext, and the platform's Cloudflare adapter refuses to be configured into
            it, so offering it here would produce a refusal from a layer that cannot name the field. Example: full.
        brotli (bool): Serve Brotli-compressed responses to clients that accept them. Example: True.
        email_obfuscation (bool): Hide e-mail addresses on the site's pages from scrapers (the CDN rewrites them and a
            small script restores them for visitors). On by default at the provider; turn it off when a page script reads
            `mailto:` links itself. Only meaningful when listed in `supported_fields`. Example: True.
        http3 (bool): Serve visitors over HTTP/3 (QUIC) when their browser supports it. Example: True.
        zero_rtt (bool): TLS 1.3 0-RTT: a returning visitor's first request is sent without waiting for the handshake.
            Faster repeat visits; replayable, so leave it off for sites whose GET requests change data. Example: False.
        tls_1_3 (bool): Offer TLS 1.3 to visitors. Example: True.
        early_hints (bool): Send 103 Early Hints so browsers start loading assets sooner. Example: False.
        hotlink_protection (bool): Refuse your images to other websites that embed them directly (hotlinking), so they
            do not use your bandwidth. Example: False.
        browser_check (bool): Challenge requests whose headers look like a known abusive bot or spammer (Browser
            Integrity Check). Example: True.
        edge_cache_ttl (SiteCdnSettingsEdgeCacheTtl): How long the CDN edge keeps a file when your site sends no cache
            header of its own, in seconds (a header from your site always wins). `provider_default` means nothing is set and
            the network's built-in default applies; it is read-only. Present only when `edge_cache_ttl` is in
            `supported_fields`; the values this network can take are in `supported_values.edge_cache_ttl`. Example: 86400.
        price_class (SiteCdnSettingsPriceClass): Which edge locations serve the site (CloudFront's price class): `100` =
            North America, Europe and Israel; `200` adds Asia, the Middle East and Africa; `all` = every edge location. A
            cost lever on the customer's own AWS bill. Present only when `price_class` is in `supported_fields`. Example:
            all.
        min_tls_version (SiteCdnSettingsMinTlsVersion): The oldest TLS version the edge accepts from visitors, on a
            network where this is a zone setting (CloudFront: the viewer certificate's security policy). A site on
            CloudFront's own `*.cloudfront.net` certificate reads `1.0`, which AWS fixes there. Present only when
            `min_tls_version` is in `supported_fields`; on Cloudflare the same control is on the security settings instead.
            Example: 1.2.
        strip_tracking_params (bool): Advert and campaign tracking parameters (gclid, gbraid, wbraid, utm tags, fbclid,
            msclkid and similar) are dropped at the CDN edge before the cache, so a visitor arriving from an advert is
            served the cached page instead of a slow uncached one. The address bar keeps them, so browser tags still read
            them; your server does not see them. On by default; switch it off for a site whose server code reads them.
            Present only when `strip_tracking_params` is in `supported_fields`. Example: True.
        supported_fields (list[str] | Unset): Which of the six settings this site's CDN can actually express. ⛔ Sent
            always and **empty rather than omitted** when there are none — a client reading absence as "all of them" would
            render five controls for a provider that has none.

            ⭐ The capability is per FIELD because the vendors make it so: read from their own published schemas, Bunny has
            no development-mode and no Brotli field, and CDN77 has neither plus no always-online. A single all-or-nothing
            flag over that matrix forces a choice between reporting success for a knob the provider ignored and refusing the
            whole patch. `PUT` answers `422` naming any field outside this list rather than dropping it — a dropped field is
            the same lie one layer up.
    """

    site_id: UUID
    supported: bool
    supported_values: SiteCdnSettingsSupportedValues
    cache_level: CdnCacheLevelReported
    development_mode: bool
    development_mode_seconds_remaining: int
    always_online: bool
    ssl_mode: CdnSslMode
    brotli: bool
    email_obfuscation: bool
    http3: bool
    zero_rtt: bool
    tls_1_3: bool
    early_hints: bool
    hotlink_protection: bool
    browser_check: bool
    edge_cache_ttl: SiteCdnSettingsEdgeCacheTtl
    price_class: SiteCdnSettingsPriceClass
    min_tls_version: SiteCdnSettingsMinTlsVersion
    strip_tracking_params: bool
    supported_fields: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        supported = self.supported

        supported_values = self.supported_values.to_dict()

        cache_level = self.cache_level.value

        development_mode = self.development_mode

        development_mode_seconds_remaining = self.development_mode_seconds_remaining

        always_online = self.always_online

        ssl_mode = self.ssl_mode.value

        brotli = self.brotli

        email_obfuscation = self.email_obfuscation

        http3 = self.http3

        zero_rtt = self.zero_rtt

        tls_1_3 = self.tls_1_3

        early_hints = self.early_hints

        hotlink_protection = self.hotlink_protection

        browser_check = self.browser_check

        edge_cache_ttl = self.edge_cache_ttl.value

        price_class = self.price_class.value

        min_tls_version = self.min_tls_version.value

        strip_tracking_params = self.strip_tracking_params

        supported_fields: list[str] | Unset = UNSET
        if not isinstance(self.supported_fields, Unset):
            supported_fields = self.supported_fields

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "supported": supported,
                "supported_values": supported_values,
                "cache_level": cache_level,
                "development_mode": development_mode,
                "development_mode_seconds_remaining": development_mode_seconds_remaining,
                "always_online": always_online,
                "ssl_mode": ssl_mode,
                "brotli": brotli,
                "email_obfuscation": email_obfuscation,
                "http3": http3,
                "zero_rtt": zero_rtt,
                "tls_1_3": tls_1_3,
                "early_hints": early_hints,
                "hotlink_protection": hotlink_protection,
                "browser_check": browser_check,
                "edge_cache_ttl": edge_cache_ttl,
                "price_class": price_class,
                "min_tls_version": min_tls_version,
                "strip_tracking_params": strip_tracking_params,
            }
        )
        if supported_fields is not UNSET:
            field_dict["supported_fields"] = supported_fields

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_cdn_settings_supported_values import SiteCdnSettingsSupportedValues  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        supported = d.pop("supported")

        supported_values = SiteCdnSettingsSupportedValues.from_dict(d.pop("supported_values"))

        cache_level = CdnCacheLevelReported(d.pop("cache_level"))

        development_mode = d.pop("development_mode")

        development_mode_seconds_remaining = d.pop("development_mode_seconds_remaining")

        always_online = d.pop("always_online")

        ssl_mode = CdnSslMode(d.pop("ssl_mode"))

        brotli = d.pop("brotli")

        email_obfuscation = d.pop("email_obfuscation")

        http3 = d.pop("http3")

        zero_rtt = d.pop("zero_rtt")

        tls_1_3 = d.pop("tls_1_3")

        early_hints = d.pop("early_hints")

        hotlink_protection = d.pop("hotlink_protection")

        browser_check = d.pop("browser_check")

        edge_cache_ttl = SiteCdnSettingsEdgeCacheTtl(d.pop("edge_cache_ttl"))

        price_class = SiteCdnSettingsPriceClass(d.pop("price_class"))

        min_tls_version = SiteCdnSettingsMinTlsVersion(d.pop("min_tls_version"))

        strip_tracking_params = d.pop("strip_tracking_params")

        supported_fields = cast(list[str], d.pop("supported_fields", UNSET))

        site_cdn_settings = cls(
            site_id=site_id,
            supported=supported,
            supported_values=supported_values,
            cache_level=cache_level,
            development_mode=development_mode,
            development_mode_seconds_remaining=development_mode_seconds_remaining,
            always_online=always_online,
            ssl_mode=ssl_mode,
            brotli=brotli,
            email_obfuscation=email_obfuscation,
            http3=http3,
            zero_rtt=zero_rtt,
            tls_1_3=tls_1_3,
            early_hints=early_hints,
            hotlink_protection=hotlink_protection,
            browser_check=browser_check,
            edge_cache_ttl=edge_cache_ttl,
            price_class=price_class,
            min_tls_version=min_tls_version,
            strip_tracking_params=strip_tracking_params,
            supported_fields=supported_fields,
        )

        site_cdn_settings.additional_properties = d
        return site_cdn_settings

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
