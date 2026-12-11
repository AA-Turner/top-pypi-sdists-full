from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.cdn_cache_level import CdnCacheLevel
from ..models.cdn_ssl_mode import CdnSslMode
from ..models.site_cdn_settings_update_edge_cache_ttl import SiteCdnSettingsUpdateEdgeCacheTtl
from ..models.site_cdn_settings_update_min_tls_version import SiteCdnSettingsUpdateMinTlsVersion
from ..models.site_cdn_settings_update_price_class import SiteCdnSettingsUpdatePriceClass
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteCdnSettingsUpdate")


@_attrs_define
class SiteCdnSettingsUpdate:
    """A **partial** update — send only what should change. An absent field is left alone, never reset, so a client that
    predates a setting cannot switch it off. Unknown properties are refused rather than discarded: on a pooled CDN
    account a zone resolves by name alone, so a body key that looked like a hostname must be impossible to submit
    quietly.

        Attributes:
            cache_level (CdnCacheLevel | Unset): How aggressively the edge treats query strings as distinct cached objects,
                least to most. Cloudflare's `bypass` is deliberately not offered: it is an emergency operator state, and a
                customer who selected it would see a site that is slower with the CDN on than off. Example: basic.
            development_mode (bool | Unset):
            always_online (bool | Unset):
            ssl_mode (CdnSslMode | Unset): The TLS leg between the edge and the origin. Cloudflare's `flexible` is
                deliberately absent — it leaves that leg in plaintext, and the platform's Cloudflare adapter refuses to be
                configured into it, so offering it here would produce a refusal from a layer that cannot name the field.
                Example: full.
            brotli (bool | Unset):
            email_obfuscation (bool | Unset):
            http3 (bool | Unset):
            zero_rtt (bool | Unset):
            tls_1_3 (bool | Unset):
            early_hints (bool | Unset):
            hotlink_protection (bool | Unset):
            browser_check (bool | Unset):
            edge_cache_ttl (SiteCdnSettingsUpdateEdgeCacheTtl | Unset): The edge's default cache lifetime in seconds.
                Refused (422) on a network that does not list it in `supported_fields`, or with a value outside
                `supported_values.edge_cache_ttl`.
            price_class (SiteCdnSettingsUpdatePriceClass | Unset): Which edge locations serve the site. Refused (422) on a
                network that does not list it in `supported_fields`, and on a site on our shared CloudFront network (its price
                class is fixed; connect your own CloudFront account to choose).
            min_tls_version (SiteCdnSettingsUpdateMinTlsVersion | Unset): The oldest TLS version the edge accepts. Refused
                (422) on a network that does not list it in `supported_fields`, and on CloudFront while the site serves on
                CloudFront's own certificate (attach a certificate for the domain first).
            strip_tracking_params (bool | Unset): Turn the advert tracking-parameter strip on or off for this site. Refused
                (422) on a network that does not list it in `supported_fields`.
    """

    cache_level: CdnCacheLevel | Unset = UNSET
    development_mode: bool | Unset = UNSET
    always_online: bool | Unset = UNSET
    ssl_mode: CdnSslMode | Unset = UNSET
    brotli: bool | Unset = UNSET
    email_obfuscation: bool | Unset = UNSET
    http3: bool | Unset = UNSET
    zero_rtt: bool | Unset = UNSET
    tls_1_3: bool | Unset = UNSET
    early_hints: bool | Unset = UNSET
    hotlink_protection: bool | Unset = UNSET
    browser_check: bool | Unset = UNSET
    edge_cache_ttl: SiteCdnSettingsUpdateEdgeCacheTtl | Unset = UNSET
    price_class: SiteCdnSettingsUpdatePriceClass | Unset = UNSET
    min_tls_version: SiteCdnSettingsUpdateMinTlsVersion | Unset = UNSET
    strip_tracking_params: bool | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        cache_level: str | Unset = UNSET
        if not isinstance(self.cache_level, Unset):
            cache_level = self.cache_level.value

        development_mode = self.development_mode

        always_online = self.always_online

        ssl_mode: str | Unset = UNSET
        if not isinstance(self.ssl_mode, Unset):
            ssl_mode = self.ssl_mode.value

        brotli = self.brotli

        email_obfuscation = self.email_obfuscation

        http3 = self.http3

        zero_rtt = self.zero_rtt

        tls_1_3 = self.tls_1_3

        early_hints = self.early_hints

        hotlink_protection = self.hotlink_protection

        browser_check = self.browser_check

        edge_cache_ttl: str | Unset = UNSET
        if not isinstance(self.edge_cache_ttl, Unset):
            edge_cache_ttl = self.edge_cache_ttl.value

        price_class: str | Unset = UNSET
        if not isinstance(self.price_class, Unset):
            price_class = self.price_class.value

        min_tls_version: str | Unset = UNSET
        if not isinstance(self.min_tls_version, Unset):
            min_tls_version = self.min_tls_version.value

        strip_tracking_params = self.strip_tracking_params

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if cache_level is not UNSET:
            field_dict["cache_level"] = cache_level
        if development_mode is not UNSET:
            field_dict["development_mode"] = development_mode
        if always_online is not UNSET:
            field_dict["always_online"] = always_online
        if ssl_mode is not UNSET:
            field_dict["ssl_mode"] = ssl_mode
        if brotli is not UNSET:
            field_dict["brotli"] = brotli
        if email_obfuscation is not UNSET:
            field_dict["email_obfuscation"] = email_obfuscation
        if http3 is not UNSET:
            field_dict["http3"] = http3
        if zero_rtt is not UNSET:
            field_dict["zero_rtt"] = zero_rtt
        if tls_1_3 is not UNSET:
            field_dict["tls_1_3"] = tls_1_3
        if early_hints is not UNSET:
            field_dict["early_hints"] = early_hints
        if hotlink_protection is not UNSET:
            field_dict["hotlink_protection"] = hotlink_protection
        if browser_check is not UNSET:
            field_dict["browser_check"] = browser_check
        if edge_cache_ttl is not UNSET:
            field_dict["edge_cache_ttl"] = edge_cache_ttl
        if price_class is not UNSET:
            field_dict["price_class"] = price_class
        if min_tls_version is not UNSET:
            field_dict["min_tls_version"] = min_tls_version
        if strip_tracking_params is not UNSET:
            field_dict["strip_tracking_params"] = strip_tracking_params

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _cache_level = d.pop("cache_level", UNSET)
        cache_level: CdnCacheLevel | Unset
        if isinstance(_cache_level, Unset):
            cache_level = UNSET
        else:
            cache_level = CdnCacheLevel(_cache_level)

        development_mode = d.pop("development_mode", UNSET)

        always_online = d.pop("always_online", UNSET)

        _ssl_mode = d.pop("ssl_mode", UNSET)
        ssl_mode: CdnSslMode | Unset
        if isinstance(_ssl_mode, Unset):
            ssl_mode = UNSET
        else:
            ssl_mode = CdnSslMode(_ssl_mode)

        brotli = d.pop("brotli", UNSET)

        email_obfuscation = d.pop("email_obfuscation", UNSET)

        http3 = d.pop("http3", UNSET)

        zero_rtt = d.pop("zero_rtt", UNSET)

        tls_1_3 = d.pop("tls_1_3", UNSET)

        early_hints = d.pop("early_hints", UNSET)

        hotlink_protection = d.pop("hotlink_protection", UNSET)

        browser_check = d.pop("browser_check", UNSET)

        _edge_cache_ttl = d.pop("edge_cache_ttl", UNSET)
        edge_cache_ttl: SiteCdnSettingsUpdateEdgeCacheTtl | Unset
        if isinstance(_edge_cache_ttl, Unset):
            edge_cache_ttl = UNSET
        else:
            edge_cache_ttl = SiteCdnSettingsUpdateEdgeCacheTtl(_edge_cache_ttl)

        _price_class = d.pop("price_class", UNSET)
        price_class: SiteCdnSettingsUpdatePriceClass | Unset
        if isinstance(_price_class, Unset):
            price_class = UNSET
        else:
            price_class = SiteCdnSettingsUpdatePriceClass(_price_class)

        _min_tls_version = d.pop("min_tls_version", UNSET)
        min_tls_version: SiteCdnSettingsUpdateMinTlsVersion | Unset
        if isinstance(_min_tls_version, Unset):
            min_tls_version = UNSET
        else:
            min_tls_version = SiteCdnSettingsUpdateMinTlsVersion(_min_tls_version)

        strip_tracking_params = d.pop("strip_tracking_params", UNSET)

        site_cdn_settings_update = cls(
            cache_level=cache_level,
            development_mode=development_mode,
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
        )

        return site_cdn_settings_update
