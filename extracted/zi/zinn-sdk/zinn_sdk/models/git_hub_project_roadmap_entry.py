from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="GitHubProjectRoadmapEntry")


@_attrs_define
class GitHubProjectRoadmapEntry:
    """
    Attributes:
        link_id (UUID | Unset):
        project_title (str | Unset):
        item_node_id (str | Unset):
        title (str | Unset):
        url (str | Unset):
        start (datetime.date | None | Unset):
        end (datetime.date | None | Unset):
        status (str | Unset):
        status_colour (str | Unset):
        overdue (bool | Unset):
        lane (str | Unset): The iteration where the project has one, the project where it does not — which is what keeps
            one timeline readable across a sprint-driven and a date-driven project at the same time.
    """

    link_id: UUID | Unset = UNSET
    project_title: str | Unset = UNSET
    item_node_id: str | Unset = UNSET
    title: str | Unset = UNSET
    url: str | Unset = UNSET
    start: datetime.date | None | Unset = UNSET
    end: datetime.date | None | Unset = UNSET
    status: str | Unset = UNSET
    status_colour: str | Unset = UNSET
    overdue: bool | Unset = UNSET
    lane: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        link_id: str | Unset = UNSET
        if not isinstance(self.link_id, Unset):
            link_id = str(self.link_id)

        project_title = self.project_title

        item_node_id = self.item_node_id

        title = self.title

        url = self.url

        start: None | str | Unset
        if isinstance(self.start, Unset):
            start = UNSET
        elif isinstance(self.start, datetime.date):
            start = self.start.isoformat()
        else:
            start = self.start

        end: None | str | Unset
        if isinstance(self.end, Unset):
            end = UNSET
        elif isinstance(self.end, datetime.date):
            end = self.end.isoformat()
        else:
            end = self.end

        status = self.status

        status_colour = self.status_colour

        overdue = self.overdue

        lane = self.lane

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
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
        if start is not UNSET:
            field_dict["start"] = start
        if end is not UNSET:
            field_dict["end"] = end
        if status is not UNSET:
            field_dict["status"] = status
        if status_colour is not UNSET:
            field_dict["status_colour"] = status_colour
        if overdue is not UNSET:
            field_dict["overdue"] = overdue
        if lane is not UNSET:
            field_dict["lane"] = lane

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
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

        def _parse_start(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                start_type_0 = datetime.date.fromisoformat(data)

                return start_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        start = _parse_start(d.pop("start", UNSET))

        def _parse_end(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                end_type_0 = datetime.date.fromisoformat(data)

                return end_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        end = _parse_end(d.pop("end", UNSET))

        status = d.pop("status", UNSET)

        status_colour = d.pop("status_colour", UNSET)

        overdue = d.pop("overdue", UNSET)

        lane = d.pop("lane", UNSET)

        git_hub_project_roadmap_entry = cls(
            link_id=link_id,
            project_title=project_title,
            item_node_id=item_node_id,
            title=title,
            url=url,
            start=start,
            end=end,
            status=status,
            status_colour=status_colour,
            overdue=overdue,
            lane=lane,
        )

        git_hub_project_roadmap_entry.additional_properties = d
        return git_hub_project_roadmap_entry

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
