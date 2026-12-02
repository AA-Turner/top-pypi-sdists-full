from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.git_hub_project_notice_kind import GitHubProjectNoticeKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="GitHubProjectNotice")


@_attrs_define
class GitHubProjectNotice:
    """
    Attributes:
        kind (GitHubProjectNoticeKind | Unset):
        link_id (UUID | Unset):
        project_title (str | Unset):
        item_node_id (str | Unset):
        title (str | Unset):
        url (str | Unset):
        detail (str | Unset):
    """

    kind: GitHubProjectNoticeKind | Unset = UNSET
    link_id: UUID | Unset = UNSET
    project_title: str | Unset = UNSET
    item_node_id: str | Unset = UNSET
    title: str | Unset = UNSET
    url: str | Unset = UNSET
    detail: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        link_id: str | Unset = UNSET
        if not isinstance(self.link_id, Unset):
            link_id = str(self.link_id)

        project_title = self.project_title

        item_node_id = self.item_node_id

        title = self.title

        url = self.url

        detail = self.detail

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if kind is not UNSET:
            field_dict["kind"] = kind
        if link_id is not UNSET:
            field_dict["link_id"] = link_id
        if project_title is not UNSET:
            field_dict["project_title"] = project_title
        if item_node_id is not UNSET:
            field_dict["item_node_id"] = item_node_id
        if title is not UNSET:
            field_dict["title"] = title
        if url is not UNSET:
            field_dict["url"] = url
        if detail is not UNSET:
            field_dict["detail"] = detail

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _kind = d.pop("kind", UNSET)
        kind: GitHubProjectNoticeKind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = GitHubProjectNoticeKind(_kind)

        _link_id = d.pop("link_id", UNSET)
        link_id: UUID | Unset
        if isinstance(_link_id, Unset):
            link_id = UNSET
        else:
            link_id = UUID(_link_id)

        project_title = d.pop("project_title", UNSET)

        item_node_id = d.pop("item_node_id", UNSET)

        title = d.pop("title", UNSET)

        url = d.pop("url", UNSET)

        detail = d.pop("detail", UNSET)

        git_hub_project_notice = cls(
            kind=kind,
            link_id=link_id,
            project_title=project_title,
            item_node_id=item_node_id,
            title=title,
            url=url,
            detail=detail,
        )

        git_hub_project_notice.additional_properties = d
        return git_hub_project_notice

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
