from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="DeployShowcaseItem")


@_attrs_define
class DeployShowcaseItem:
    """
    Attributes:
        id (UUID):
        title (str):
        summary (str):
        summary_locale (str):
        url (str):
        picture_url (None | str):
        house (bool):
    """

    id: UUID
    title: str
    summary: str
    summary_locale: str
    url: str
    picture_url: None | str
    house: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        title = self.title

        summary = self.summary

        summary_locale = self.summary_locale

        url = self.url

        picture_url: None | str
        picture_url = self.picture_url

        house = self.house

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "title": title,
                "summary": summary,
                "summary_locale": summary_locale,
                "url": url,
                "picture_url": picture_url,
                "house": house,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        title = d.pop("title")

        summary = d.pop("summary")

        summary_locale = d.pop("summary_locale")

        url = d.pop("url")

        def _parse_picture_url(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        picture_url = _parse_picture_url(d.pop("picture_url"))

        house = d.pop("house")

        deploy_showcase_item = cls(
            id=id,
            title=title,
            summary=summary,
            summary_locale=summary_locale,
            url=url,
            picture_url=picture_url,
            house=house,
        )

        deploy_showcase_item.additional_properties = d
        return deploy_showcase_item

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
