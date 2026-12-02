from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteBlueprintDeployRequest")


@_attrs_define
class SiteBlueprintDeployRequest:
    """
    Attributes:
        blueprint_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        site_title (str | Unset): The copy's WordPress site title, one line. Blank or omitted means a fresh one is
            chosen (`getSiteBlueprintTitleSuggestion`). ⛔ A copy never keeps the original site's title or tagline, which
            would link the sites.
        tagline (str | Unset): The copy's WordPress tagline, one line. Blank or omitted means a fresh one is chosen.
    """

    blueprint_id: UUID
    site_title: str | Unset = UNSET
    tagline: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        blueprint_id = str(self.blueprint_id)

        site_title = self.site_title

        tagline = self.tagline

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "blueprint_id": blueprint_id,
            }
        )
        if site_title is not UNSET:
            field_dict["site_title"] = site_title
        if tagline is not UNSET:
            field_dict["tagline"] = tagline

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        blueprint_id = UUID(d.pop("blueprint_id"))

        site_title = d.pop("site_title", UNSET)

        tagline = d.pop("tagline", UNSET)

        site_blueprint_deploy_request = cls(
            blueprint_id=blueprint_id,
            site_title=site_title,
            tagline=tagline,
        )

        site_blueprint_deploy_request.additional_properties = d
        return site_blueprint_deploy_request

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
