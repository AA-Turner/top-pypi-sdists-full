from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_brief_versions_item_brief import AdsBriefVersionsItemBrief


T = TypeVar("T", bound="AdsBriefVersionsItem")


@_attrs_define
class AdsBriefVersionsItem:
    """
    Attributes:
        id (UUID):
        at (datetime.datetime):
        by (str):
        brief (AdsBriefVersionsItemBrief):
        undone_at (datetime.datetime | None):
    """

    id: UUID
    at: datetime.datetime
    by: str
    brief: AdsBriefVersionsItemBrief
    undone_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        at = self.at.isoformat()

        by = self.by

        brief = self.brief.to_dict()

        undone_at: None | str
        if isinstance(self.undone_at, datetime.datetime):
            undone_at = self.undone_at.isoformat()
        else:
            undone_at = self.undone_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "at": at,
                "by": by,
                "brief": brief,
                "undone_at": undone_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_brief_versions_item_brief import AdsBriefVersionsItemBrief  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        at = datetime.datetime.fromisoformat(d.pop("at"))

        by = d.pop("by")

        brief = AdsBriefVersionsItemBrief.from_dict(d.pop("brief"))

        def _parse_undone_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                undone_at_type_0 = datetime.datetime.fromisoformat(data)

                return undone_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        undone_at = _parse_undone_at(d.pop("undone_at"))

        ads_brief_versions_item = cls(
            id=id,
            at=at,
            by=by,
            brief=brief,
            undone_at=undone_at,
        )

        ads_brief_versions_item.additional_properties = d
        return ads_brief_versions_item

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
