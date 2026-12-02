from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.platform_seo_target_state import PlatformSeoTargetState
from ..types import UNSET, Unset

T = TypeVar("T", bound="PlatformSeoTarget")


@_attrs_define
class PlatformSeoTarget:
    """One monitored prefix of our own site, with its latest reading.

    Attributes:
        target (str): The exact prefix queried, e.g. `zinndigital.com/fr`.
        locale (str): The locale this prefix serves, or `""` for the whole site.
        label (str):
        state (PlatformSeoTargetState): `unknown` means OUR provider could not answer — it is not a statement about the
            site and must not be rendered like `not_indexed`.
        estimated_indexed_pages (int | None | Unset): The search engine's loose upper bound for this prefix. **Not a
            page count** — it will not match Search Console. `null` = no figure supplied.
        sample_urls (list[str] | Unset):
        checked_at (datetime.datetime | None | Unset):
    """

    target: str
    locale: str
    label: str
    state: PlatformSeoTargetState
    estimated_indexed_pages: int | None | Unset = UNSET
    sample_urls: list[str] | Unset = UNSET
    checked_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        target = self.target

        locale = self.locale

        label = self.label

        state = self.state.value

        estimated_indexed_pages: int | None | Unset
        if isinstance(self.estimated_indexed_pages, Unset):
            estimated_indexed_pages = UNSET
        else:
            estimated_indexed_pages = self.estimated_indexed_pages

        sample_urls: list[str] | Unset = UNSET
        if not isinstance(self.sample_urls, Unset):
            sample_urls = self.sample_urls

        checked_at: None | str | Unset
        if isinstance(self.checked_at, Unset):
            checked_at = UNSET
        elif isinstance(self.checked_at, datetime.datetime):
            checked_at = self.checked_at.isoformat()
        else:
            checked_at = self.checked_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "target": target,
                "locale": locale,
                "label": label,
                "state": state,
            }
        )
        if estimated_indexed_pages is not UNSET:
            field_dict["estimated_indexed_pages"] = estimated_indexed_pages
        if sample_urls is not UNSET:
            field_dict["sample_urls"] = sample_urls
        if checked_at is not UNSET:
            field_dict["checked_at"] = checked_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        target = d.pop("target")

        locale = d.pop("locale")

        label = d.pop("label")

        state = PlatformSeoTargetState(d.pop("state"))

        def _parse_estimated_indexed_pages(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        estimated_indexed_pages = _parse_estimated_indexed_pages(d.pop("estimated_indexed_pages", UNSET))

        sample_urls = cast(list[str], d.pop("sample_urls", UNSET))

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

        platform_seo_target = cls(
            target=target,
            locale=locale,
            label=label,
            state=state,
            estimated_indexed_pages=estimated_indexed_pages,
            sample_urls=sample_urls,
            checked_at=checked_at,
        )

        platform_seo_target.additional_properties = d
        return platform_seo_target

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
