from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.fix_queue_item_state import FixQueueItemState

T = TypeVar("T", bound="FixQueueItem")


@_attrs_define
class FixQueueItem:
    """
    Attributes:
        id (UUID):
        title (str):
        source (str):
        sig (str):
        state (FixQueueItemState):
        where (str):
        what (str):
        resolution (str):
        last_seen_at (datetime.datetime | None):
        created_at (datetime.datetime):
    """

    id: UUID
    title: str
    source: str
    sig: str
    state: FixQueueItemState
    where: str
    what: str
    resolution: str
    last_seen_at: datetime.datetime | None
    created_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        title = self.title

        source = self.source

        sig = self.sig

        state = self.state.value

        where = self.where

        what = self.what

        resolution = self.resolution

        last_seen_at: None | str
        if isinstance(self.last_seen_at, datetime.datetime):
            last_seen_at = self.last_seen_at.isoformat()
        else:
            last_seen_at = self.last_seen_at

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "title": title,
                "source": source,
                "sig": sig,
                "state": state,
                "where": where,
                "what": what,
                "resolution": resolution,
                "last_seen_at": last_seen_at,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        title = d.pop("title")

        source = d.pop("source")

        sig = d.pop("sig")

        state = FixQueueItemState(d.pop("state"))

        where = d.pop("where")

        what = d.pop("what")

        resolution = d.pop("resolution")

        def _parse_last_seen_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_seen_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_seen_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_seen_at = _parse_last_seen_at(d.pop("last_seen_at"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        fix_queue_item = cls(
            id=id,
            title=title,
            source=source,
            sig=sig,
            state=state,
            where=where,
            what=what,
            resolution=resolution,
            last_seen_at=last_seen_at,
            created_at=created_at,
        )

        fix_queue_item.additional_properties = d
        return fix_queue_item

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
