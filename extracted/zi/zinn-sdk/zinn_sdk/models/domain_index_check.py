from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.domain_index_check_state import DomainIndexCheckState
from ..types import UNSET, Unset

T = TypeVar("T", bound="DomainIndexCheck")


@_attrs_define
class DomainIndexCheck:
    """A domain's search-index reading, or an explicit statement that there is not one. `state` is the field to branch on —
    **never infer "not indexed" from a null**.

        Attributes:
            fqdn (str):
            state (DomainIndexCheckState): `indexed` — the provider answered and the search engine has this site.
                `not_indexed` — the provider answered and the search engine has nothing. A real measurement, and the one state
                worth alerting a customer about. `unknown` — the provider was asked and could not tell us (outage, allowance, or
                credential). This is a statement about **us**, not about the site, and must never be rendered like
                `not_indexed`. `never_checked` — no check has been run yet.
            is_stale (bool): True when the reading is older than the 7-day monitoring window, or absent entirely. A hint
                that a fresh check is worth its allowance — not an indication the result is wrong.
            checked_at (datetime.datetime | None | Unset): When the stored check ran. Null when never checked.
            estimated_indexed_pages (int | None | Unset): The search engine's own loose upper bound for how many pages of
                this site it holds. **An estimate, not an authoritative count** — it routinely differs from Search Console by
                several times over. Null when the provider supplied no figure; `0` is a measured zero. Render it as a trend,
                never as "N pages indexed".
            sample_urls (list[str] | Unset): A few URLs the search engine returned, so a customer can confirm the right site
                was matched. Evidence, not a sitemap — capped at five.
            next_check_at (datetime.datetime | None | Unset): When this domain is next due for an automatic check. Indexed
                sites are re-checked monthly, missing ones daily, and unknown ones within hours. On the site door (`GET
                /v1/sites/{siteId}/index-check`) a `never_checked` site carries the date its FIRST automatic check runs (a week
                after the site was created, or now once that is past); `null` when the sweep will not check it (a preview
                hostname, or a site that is not live).
    """

    fqdn: str
    state: DomainIndexCheckState
    is_stale: bool
    checked_at: datetime.datetime | None | Unset = UNSET
    estimated_indexed_pages: int | None | Unset = UNSET
    sample_urls: list[str] | Unset = UNSET
    next_check_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        fqdn = self.fqdn

        state = self.state.value

        is_stale = self.is_stale

        checked_at: None | str | Unset
        if isinstance(self.checked_at, Unset):
            checked_at = UNSET
        elif isinstance(self.checked_at, datetime.datetime):
            checked_at = self.checked_at.isoformat()
        else:
            checked_at = self.checked_at

        estimated_indexed_pages: int | None | Unset
        if isinstance(self.estimated_indexed_pages, Unset):
            estimated_indexed_pages = UNSET
        else:
            estimated_indexed_pages = self.estimated_indexed_pages

        sample_urls: list[str] | Unset = UNSET
        if not isinstance(self.sample_urls, Unset):
            sample_urls = self.sample_urls

        next_check_at: None | str | Unset
        if isinstance(self.next_check_at, Unset):
            next_check_at = UNSET
        elif isinstance(self.next_check_at, datetime.datetime):
            next_check_at = self.next_check_at.isoformat()
        else:
            next_check_at = self.next_check_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "fqdn": fqdn,
                "state": state,
                "is_stale": is_stale,
            }
        )
        if checked_at is not UNSET:
            field_dict["checked_at"] = checked_at
        if estimated_indexed_pages is not UNSET:
            field_dict["estimated_indexed_pages"] = estimated_indexed_pages
        if sample_urls is not UNSET:
            field_dict["sample_urls"] = sample_urls
        if next_check_at is not UNSET:
            field_dict["next_check_at"] = next_check_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        fqdn = d.pop("fqdn")

        state = DomainIndexCheckState(d.pop("state"))

        is_stale = d.pop("is_stale")

        def _parse_checked_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        checked_at = _parse_checked_at(d.pop("checked_at", UNSET))

        def _parse_estimated_indexed_pages(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        estimated_indexed_pages = _parse_estimated_indexed_pages(d.pop("estimated_indexed_pages", UNSET))

        sample_urls = cast(list[str], d.pop("sample_urls", UNSET))

        def _parse_next_check_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                next_check_at_type_0 = datetime.datetime.fromisoformat(data)

                return next_check_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        next_check_at = _parse_next_check_at(d.pop("next_check_at", UNSET))

        domain_index_check = cls(
            fqdn=fqdn,
            state=state,
            is_stale=is_stale,
            checked_at=checked_at,
            estimated_indexed_pages=estimated_indexed_pages,
            sample_urls=sample_urls,
            next_check_at=next_check_at,
        )

        domain_index_check.additional_properties = d
        return domain_index_check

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
