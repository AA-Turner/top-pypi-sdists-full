from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.bulk_job_params_canonical_host import BulkJobParamsCanonicalHost
from ..models.bulk_job_params_core import BulkJobParamsCore
from ..models.bulk_job_params_mode import BulkJobParamsMode
from ..models.bulk_job_params_ring import BulkJobParamsRing
from ..types import UNSET, Unset

T = TypeVar("T", bound="BulkJobParams")


@_attrs_define
class BulkJobParams:
    """The operation's arguments. Which keys are read depends on `operation`: `plugin_install` takes `slugs` + `activate`;
    `plugin_activate`, `plugin_deactivate` and `plugin_remove` take a single `slug`; `plugin_update` takes `slugs` and
    treats an empty list as *"everything with an update waiting"*, which is what a bulk update means in practice;
    `theme_install` takes `slug` + `activate`; `blueprint_apply` takes `blueprint_id`; `wp_search_replace` takes
    `search` + `replace`; `stack_apply`, `core_update` and `application_install` take nothing. ⛔ `application_install`
    deliberately accepts no `admin_email` or title: they come from the site's own blueprint and plan, exactly as they do
    for a single-site provision, because a bulk field for them is an account-takeover primitive with a form in front of
    it.

        Attributes:
            slug (str | Unset):  Example: wordpress-seo.
            slugs (list[str] | Unset):  Example: ['wordpress-seo', 'wp-super-cache'].
            search (str | Unset): `wp_search_replace` only. The exact text to find. ⛔ Free text rather than a slug — a
                customer legitimately searches for a whole URL with a query string — so it is bounded by length rather than by a
                character class, and it is **refused rather than sanitised** when it does not fit: a truncated search term is a
                *different* search term, and running it would rewrite rows nobody named. It may not be empty. Example:
                http://old.example.com.
            replace (str | Unset): `wp_search_replace` only. What to put in its place. ⭐ May be an empty string, and that
                asymmetry with `search` is deliberate: an empty replacement is a **deletion**, which is a real and common
                network-wide instruction. Refusing it to look symmetrical would remove a capability. It may not equal `search` —
                that would rewrite and re-serialise every matching row for a guaranteed zero change. Example:
                https://new.example.com.
            activate (bool | Unset): Activate after installing. `false` is what a staged rollout of something risky wants —
                put the files on every site, switch it on later. Deliberately not the default: "installed but dormant" is the
                surprising outcome, so it is asked for. Default: True.
            blueprint_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            path (str | Unset): `find_file` and `delete_file` only. One exact path inside each site's document root (`wp-
                content/uploads/old.php`); a leading `/` means the same. Refused, never sanitised: wildcards, `..`, a part
                starting with `-`, control characters. Only a regular file is touched — never a folder or a link — and only
                inside the root. `delete_file` also refuses WordPress core and config files; a deleted file is kept in an
                archive on the server for 30 days. Example: wp-content/uploads/old.php.
            version (str | Unset): `php_version` only. The PHP version to switch to (`8.3`). Each site's line decides
                whether it is allowed, exactly as the single-site switch does. Example: 8.3.
            enabled (bool | Unset): `force_https` only. `true` forces HTTPS, `false` stops forcing it.
            canonical_host (BulkJobParamsCanonicalHost | Unset): `canonical_www` only. Serve on the bare domain or on `www`.
            mode (BulkJobParamsMode | Unset): `country_lock` only. `allow` lets in only `countries`, `block` refuses them,
                `off` removes the rule. Sent together with `countries`, never alone — one flipped in isolation would invert who
                can reach the site.
            countries (list[str] | Unset): `country_lock` only. ISO 3166-1 alpha-2 codes. Example: ['GB', 'IE'].
            exempt_search_engines (bool | Unset): `country_lock` only. Verified search-engine crawlers stay exempt by
                default, because a one-country allow-list otherwise de-indexes the site it exists to rank. Default: True.
            core (BulkJobParamsCore | Unset): `wp_auto_updates` only. WordPress core automatic updates.
            plugins (bool | Unset): `wp_auto_updates` only. Plugin automatic updates on or off.
            themes (bool | Unset): `wp_auto_updates` only. Theme automatic updates on or off.
            ring (BulkJobParamsRing | Unset): `wp_auto_updates` only. The update ring; `general` unless opted in early.
                Default: BulkJobParamsRing.GENERAL.
    """

    slug: str | Unset = UNSET
    slugs: list[str] | Unset = UNSET
    search: str | Unset = UNSET
    replace: str | Unset = UNSET
    activate: bool | Unset = True
    blueprint_id: UUID | Unset = UNSET
    path: str | Unset = UNSET
    version: str | Unset = UNSET
    enabled: bool | Unset = UNSET
    canonical_host: BulkJobParamsCanonicalHost | Unset = UNSET
    mode: BulkJobParamsMode | Unset = UNSET
    countries: list[str] | Unset = UNSET
    exempt_search_engines: bool | Unset = True
    core: BulkJobParamsCore | Unset = UNSET
    plugins: bool | Unset = UNSET
    themes: bool | Unset = UNSET
    ring: BulkJobParamsRing | Unset = BulkJobParamsRing.GENERAL

    def to_dict(self) -> dict[str, Any]:
        slug = self.slug

        slugs: list[str] | Unset = UNSET
        if not isinstance(self.slugs, Unset):
            slugs = self.slugs

        search = self.search

        replace = self.replace

        activate = self.activate

        blueprint_id: str | Unset = UNSET
        if not isinstance(self.blueprint_id, Unset):
            blueprint_id = str(self.blueprint_id)

        path = self.path

        version = self.version

        enabled = self.enabled

        canonical_host: str | Unset = UNSET
        if not isinstance(self.canonical_host, Unset):
            canonical_host = self.canonical_host.value

        mode: str | Unset = UNSET
        if not isinstance(self.mode, Unset):
            mode = self.mode.value

        countries: list[str] | Unset = UNSET
        if not isinstance(self.countries, Unset):
            countries = self.countries

        exempt_search_engines = self.exempt_search_engines

        core: str | Unset = UNSET
        if not isinstance(self.core, Unset):
            core = self.core.value

        plugins = self.plugins

        themes = self.themes

        ring: str | Unset = UNSET
        if not isinstance(self.ring, Unset):
            ring = self.ring.value

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if slug is not UNSET:
            field_dict["slug"] = slug
        if slugs is not UNSET:
            field_dict["slugs"] = slugs
        if search is not UNSET:
            field_dict["search"] = search
        if replace is not UNSET:
            field_dict["replace"] = replace
        if activate is not UNSET:
            field_dict["activate"] = activate
        if blueprint_id is not UNSET:
            field_dict["blueprint_id"] = blueprint_id
        if path is not UNSET:
            field_dict["path"] = path
        if version is not UNSET:
            field_dict["version"] = version
        if enabled is not UNSET:
            field_dict["enabled"] = enabled
        if canonical_host is not UNSET:
            field_dict["canonical_host"] = canonical_host
        if mode is not UNSET:
            field_dict["mode"] = mode
        if countries is not UNSET:
            field_dict["countries"] = countries
        if exempt_search_engines is not UNSET:
            field_dict["exempt_search_engines"] = exempt_search_engines
        if core is not UNSET:
            field_dict["core"] = core
        if plugins is not UNSET:
            field_dict["plugins"] = plugins
        if themes is not UNSET:
            field_dict["themes"] = themes
        if ring is not UNSET:
            field_dict["ring"] = ring

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        slug = d.pop("slug", UNSET)

        slugs = cast(list[str], d.pop("slugs", UNSET))

        search = d.pop("search", UNSET)

        replace = d.pop("replace", UNSET)

        activate = d.pop("activate", UNSET)

        _blueprint_id = d.pop("blueprint_id", UNSET)
        blueprint_id: UUID | Unset
        if isinstance(_blueprint_id, Unset):
            blueprint_id = UNSET
        else:
            blueprint_id = UUID(_blueprint_id)

        path = d.pop("path", UNSET)

        version = d.pop("version", UNSET)

        enabled = d.pop("enabled", UNSET)

        _canonical_host = d.pop("canonical_host", UNSET)
        canonical_host: BulkJobParamsCanonicalHost | Unset
        if isinstance(_canonical_host, Unset):
            canonical_host = UNSET
        else:
            canonical_host = BulkJobParamsCanonicalHost(_canonical_host)

        _mode = d.pop("mode", UNSET)
        mode: BulkJobParamsMode | Unset
        if isinstance(_mode, Unset):
            mode = UNSET
        else:
            mode = BulkJobParamsMode(_mode)

        countries = cast(list[str], d.pop("countries", UNSET))

        exempt_search_engines = d.pop("exempt_search_engines", UNSET)

        _core = d.pop("core", UNSET)
        core: BulkJobParamsCore | Unset
        if isinstance(_core, Unset):
            core = UNSET
        else:
            core = BulkJobParamsCore(_core)

        plugins = d.pop("plugins", UNSET)

        themes = d.pop("themes", UNSET)

        _ring = d.pop("ring", UNSET)
        ring: BulkJobParamsRing | Unset
        if isinstance(_ring, Unset):
            ring = UNSET
        else:
            ring = BulkJobParamsRing(_ring)

        bulk_job_params = cls(
            slug=slug,
            slugs=slugs,
            search=search,
            replace=replace,
            activate=activate,
            blueprint_id=blueprint_id,
            path=path,
            version=version,
            enabled=enabled,
            canonical_host=canonical_host,
            mode=mode,
            countries=countries,
            exempt_search_engines=exempt_search_engines,
            core=core,
            plugins=plugins,
            themes=themes,
            ring=ring,
        )

        return bulk_job_params
