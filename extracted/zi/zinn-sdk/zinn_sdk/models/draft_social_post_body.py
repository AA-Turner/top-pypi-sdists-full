from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="DraftSocialPostBody")


@_attrs_define
class DraftSocialPostBody:
    """
    Attributes:
        title (str): What the post is about.
        org_id (UUID | Unset): The organisation to write for. Optional for a caller with one.
        summary (str | Unset): Optional standfirst or notes the writer works from.
        link (str | Unset): Optional link the post points to.
        connection_ids (list[UUID] | Unset): Only these connected channels. Omit for every one.
    """

    title: str
    org_id: UUID | Unset = UNSET
    summary: str | Unset = UNSET
    link: str | Unset = UNSET
    connection_ids: list[UUID] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        title = self.title

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        summary = self.summary

        link = self.link

        connection_ids: list[str] | Unset = UNSET
        if not isinstance(self.connection_ids, Unset):
            connection_ids = []
            for connection_ids_item_data in self.connection_ids:
                connection_ids_item = str(connection_ids_item_data)
                connection_ids.append(connection_ids_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "title": title,
            }
        )
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if summary is not UNSET:
            field_dict["summary"] = summary
        if link is not UNSET:
            field_dict["link"] = link
        if connection_ids is not UNSET:
            field_dict["connection_ids"] = connection_ids

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        title = d.pop("title")

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        summary = d.pop("summary", UNSET)

        link = d.pop("link", UNSET)

        _connection_ids = d.pop("connection_ids", UNSET)
        connection_ids: list[UUID] | Unset = UNSET
        if _connection_ids is not UNSET:
            connection_ids = []
            for connection_ids_item_data in _connection_ids:
                connection_ids_item = UUID(connection_ids_item_data)

                connection_ids.append(connection_ids_item)

        draft_social_post_body = cls(
            title=title,
            org_id=org_id,
            summary=summary,
            link=link,
            connection_ids=connection_ids,
        )

        draft_social_post_body.additional_properties = d
        return draft_social_post_body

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
