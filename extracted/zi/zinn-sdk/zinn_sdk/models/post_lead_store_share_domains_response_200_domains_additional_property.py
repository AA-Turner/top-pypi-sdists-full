from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.post_lead_store_share_domains_response_200_domains_additional_property_project import (
    PostLeadStoreShareDomainsResponse200DomainsAdditionalPropertyProject,
)

T = TypeVar("T", bound="PostLeadStoreShareDomainsResponse200DomainsAdditionalProperty")


@_attrs_define
class PostLeadStoreShareDomainsResponse200DomainsAdditionalProperty:
    """
    Attributes:
        alive (bool | None):
        http_status (int | None):
        technologies (list[str]):
        classification (str):
        niches (list[str]):
        language (str):
        checked_at (datetime.datetime):
        project (PostLeadStoreShareDomainsResponse200DomainsAdditionalPropertyProject):
    """

    alive: bool | None
    http_status: int | None
    technologies: list[str]
    classification: str
    niches: list[str]
    language: str
    checked_at: datetime.datetime
    project: PostLeadStoreShareDomainsResponse200DomainsAdditionalPropertyProject
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        alive: bool | None
        alive = self.alive

        http_status: int | None
        http_status = self.http_status

        technologies = self.technologies

        classification = self.classification

        niches = self.niches

        language = self.language

        checked_at = self.checked_at.isoformat()

        project = self.project.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "alive": alive,
                "http_status": http_status,
                "technologies": technologies,
                "classification": classification,
                "niches": niches,
                "language": language,
                "checked_at": checked_at,
                "project": project,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_alive(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        alive = _parse_alive(d.pop("alive"))

        def _parse_http_status(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        http_status = _parse_http_status(d.pop("http_status"))

        technologies = cast(list[str], d.pop("technologies"))

        classification = d.pop("classification")

        niches = cast(list[str], d.pop("niches"))

        language = d.pop("language")

        checked_at = datetime.datetime.fromisoformat(d.pop("checked_at"))

        project = PostLeadStoreShareDomainsResponse200DomainsAdditionalPropertyProject(d.pop("project"))

        post_lead_store_share_domains_response_200_domains_additional_property = cls(
            alive=alive,
            http_status=http_status,
            technologies=technologies,
            classification=classification,
            niches=niches,
            language=language,
            checked_at=checked_at,
            project=project,
        )

        post_lead_store_share_domains_response_200_domains_additional_property.additional_properties = d
        return post_lead_store_share_domains_response_200_domains_additional_property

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
