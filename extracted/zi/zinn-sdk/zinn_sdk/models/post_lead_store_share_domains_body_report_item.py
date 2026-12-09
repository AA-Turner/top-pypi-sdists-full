from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PostLeadStoreShareDomainsBodyReportItem")


@_attrs_define
class PostLeadStoreShareDomainsBodyReportItem:
    """
    Attributes:
        domain (str):
        alive (bool | None | Unset): true the site answered, false dead, omitted = not fetched.
        http_status (int | None | Unset):
        technologies (list[str] | Unset):
        classification (str | Unset): The project's classifier verdict (store, agency, parked, spam, ...).
        niches (list[str] | Unset):
        language (str | Unset):
        checked_at (datetime.datetime | Unset): When the check ran; omitted = now.
    """

    domain: str
    alive: bool | None | Unset = UNSET
    http_status: int | None | Unset = UNSET
    technologies: list[str] | Unset = UNSET
    classification: str | Unset = UNSET
    niches: list[str] | Unset = UNSET
    language: str | Unset = UNSET
    checked_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domain = self.domain

        alive: bool | None | Unset
        if isinstance(self.alive, Unset):
            alive = UNSET
        else:
            alive = self.alive

        http_status: int | None | Unset
        if isinstance(self.http_status, Unset):
            http_status = UNSET
        else:
            http_status = self.http_status

        technologies: list[str] | Unset = UNSET
        if not isinstance(self.technologies, Unset):
            technologies = self.technologies

        classification = self.classification

        niches: list[str] | Unset = UNSET
        if not isinstance(self.niches, Unset):
            niches = self.niches

        language = self.language

        checked_at: str | Unset = UNSET
        if not isinstance(self.checked_at, Unset):
            checked_at = self.checked_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "domain": domain,
            }
        )
        if alive is not UNSET:
            field_dict["alive"] = alive
        if http_status is not UNSET:
            field_dict["http_status"] = http_status
        if technologies is not UNSET:
            field_dict["technologies"] = technologies
        if classification is not UNSET:
            field_dict["classification"] = classification
        if niches is not UNSET:
            field_dict["niches"] = niches
        if language is not UNSET:
            field_dict["language"] = language
        if checked_at is not UNSET:
            field_dict["checked_at"] = checked_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        domain = d.pop("domain")

        def _parse_alive(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        alive = _parse_alive(d.pop("alive", UNSET))

        def _parse_http_status(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        http_status = _parse_http_status(d.pop("http_status", UNSET))

        technologies = cast(list[str], d.pop("technologies", UNSET))

        classification = d.pop("classification", UNSET)

        niches = cast(list[str], d.pop("niches", UNSET))

        language = d.pop("language", UNSET)

        _checked_at = d.pop("checked_at", UNSET)
        checked_at: datetime.datetime | Unset
        if isinstance(_checked_at, Unset):
            checked_at = UNSET
        else:
            checked_at = datetime.datetime.fromisoformat(_checked_at)

        post_lead_store_share_domains_body_report_item = cls(
            domain=domain,
            alive=alive,
            http_status=http_status,
            technologies=technologies,
            classification=classification,
            niches=niches,
            language=language,
            checked_at=checked_at,
        )

        post_lead_store_share_domains_body_report_item.additional_properties = d
        return post_lead_store_share_domains_body_report_item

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
