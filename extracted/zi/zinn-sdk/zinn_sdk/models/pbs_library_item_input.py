from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.pbs_library_item_input_kind import PbsLibraryItemInputKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="PbsLibraryItemInput")


@_attrs_define
class PbsLibraryItemInput:
    """
    Attributes:
        kind (PbsLibraryItemInputKind | Unset):
        title (str | Unset):
        tags (list[str] | Unset):
        content (Any | Unset): The design (block markup + styles), at most 2 MB as JSON.
        images (list[str] | Unset):
        team_id (None | Unset | UUID):
    """

    kind: PbsLibraryItemInputKind | Unset = UNSET
    title: str | Unset = UNSET
    tags: list[str] | Unset = UNSET
    content: Any | Unset = UNSET
    images: list[str] | Unset = UNSET
    team_id: None | Unset | UUID = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        title = self.title

        tags: list[str] | Unset = UNSET
        if not isinstance(self.tags, Unset):
            tags = self.tags

        content = self.content

        images: list[str] | Unset = UNSET
        if not isinstance(self.images, Unset):
            images = self.images

        team_id: None | str | Unset
        if isinstance(self.team_id, Unset):
            team_id = UNSET
        elif isinstance(self.team_id, UUID):
            team_id = str(self.team_id)
        else:
            team_id = self.team_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if kind is not UNSET:
            field_dict["kind"] = kind
        if title is not UNSET:
            field_dict["title"] = title
        if tags is not UNSET:
            field_dict["tags"] = tags
        if content is not UNSET:
            field_dict["content"] = content
        if images is not UNSET:
            field_dict["images"] = images
        if team_id is not UNSET:
            field_dict["team_id"] = team_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _kind = d.pop("kind", UNSET)
        kind: PbsLibraryItemInputKind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = PbsLibraryItemInputKind(_kind)

        title = d.pop("title", UNSET)

        tags = cast(list[str], d.pop("tags", UNSET))

        content = d.pop("content", UNSET)

        images = cast(list[str], d.pop("images", UNSET))

        def _parse_team_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                team_id_type_0 = UUID(data)

                return team_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        team_id = _parse_team_id(d.pop("team_id", UNSET))

        pbs_library_item_input = cls(
            kind=kind,
            title=title,
            tags=tags,
            content=content,
            images=images,
            team_id=team_id,
        )

        pbs_library_item_input.additional_properties = d
        return pbs_library_item_input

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
