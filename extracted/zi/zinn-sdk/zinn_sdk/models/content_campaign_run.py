from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.content_run_state import ContentRunState
from ..types import UNSET, Unset

T = TypeVar("T", bound="ContentCampaignRun")


@_attrs_define
class ContentCampaignRun:
    """
    Attributes:
        id (str):
        topic (str):
        state (ContentRunState): Where a run got to. `partial` is a real, honest, terminal answer and not a euphemism:
            some sites published and some did not, nothing is left to try, and the failures can be resumed without touching
            the successes.
        sites (int):
        editable (bool): Whether this article can still be moved or cancelled. False once it has started — its copy
            exists and its placements carry their own times.
        starts_at (datetime.datetime | None | Unset):
    """

    id: str
    topic: str
    state: ContentRunState
    sites: int
    editable: bool
    starts_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        topic = self.topic

        state = self.state.value

        sites = self.sites

        editable = self.editable

        starts_at: None | str | Unset
        if isinstance(self.starts_at, Unset):
            starts_at = UNSET
        elif isinstance(self.starts_at, datetime.datetime):
            starts_at = self.starts_at.isoformat()
        else:
            starts_at = self.starts_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "topic": topic,
                "state": state,
                "sites": sites,
                "editable": editable,
            }
        )
        if starts_at is not UNSET:
            field_dict["starts_at"] = starts_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        topic = d.pop("topic")

        state = ContentRunState(d.pop("state"))

        sites = d.pop("sites")

        editable = d.pop("editable")

        def _parse_starts_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                starts_at_type_0 = datetime.datetime.fromisoformat(data)

                return starts_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        starts_at = _parse_starts_at(d.pop("starts_at", UNSET))

        content_campaign_run = cls(
            id=id,
            topic=topic,
            state=state,
            sites=sites,
            editable=editable,
            starts_at=starts_at,
        )

        content_campaign_run.additional_properties = d
        return content_campaign_run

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
