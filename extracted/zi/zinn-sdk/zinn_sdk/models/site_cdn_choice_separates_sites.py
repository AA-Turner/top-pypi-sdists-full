from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SiteCdnChoiceSeparatesSites")


@_attrs_define
class SiteCdnChoiceSeparatesSites:
    """Per vendor in `vendors`: can two of **your** sites be placed on different accounts of it? This is the Footprint-Free
    promise stated as a fact about the pool, and it is arithmetic rather than a badge — measured 2026-09-09, three zones
    inside one Cloudflare account answer on one nameserver pair and a zone in another account answers on a different
    one, so a Cloudflare account *is* a nameserver identity. A vendor we hold one usable account of cannot separate
    anything: fifty sites on it all share it, and they are linkable to each other by a reverse-nameserver lookup.

    ⛔ A boolean, never a count. No account identifiers, no labels, no totals, and nothing about any other tenant's
    placement — a picker needs to know that a choice keeps the promise, not how much capacity sits behind it.

    ⛔ It is computed for the accounts serving **this** organization, so a customer whose own connected account is the
    only one is told `false` even where the platform pool is large. That is the true answer to their question, which is
    about their own sites.

        Example:
            {'cloudflare': True, 'fastly': False}

    """

    additional_properties: dict[str, bool] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_cdn_choice_separates_sites = cls()

        site_cdn_choice_separates_sites.additional_properties = d
        return site_cdn_choice_separates_sites

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> bool:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: bool) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
