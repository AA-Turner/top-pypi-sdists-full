from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteEventReportRequestEventsItem")


@_attrs_define
class SiteEventReportRequestEventsItem:
    """
    Attributes:
        kind (str):
        object_name (str | Unset):
        object_slug (str | Unset):
        from_version (str | Unset):
        to_version (str | Unset):
        at (int | Unset): Unix seconds, when it happened on the site. Omitted defaults to receipt time; never clamped
            forward, because a late webhook is late, not wrong.
    """

    kind: str
    object_name: str | Unset = UNSET
    object_slug: str | Unset = UNSET
    from_version: str | Unset = UNSET
    to_version: str | Unset = UNSET
    at: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind

        object_name = self.object_name

        object_slug = self.object_slug

        from_version = self.from_version

        to_version = self.to_version

        at = self.at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
            }
        )
        if object_name is not UNSET:
            field_dict["object_name"] = object_name
        if object_slug is not UNSET:
            field_dict["object_slug"] = object_slug
        if from_version is not UNSET:
            field_dict["from_version"] = from_version
        if to_version is not UNSET:
            field_dict["to_version"] = to_version
        if at is not UNSET:
            field_dict["at"] = at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = d.pop("kind")

        object_name = d.pop("object_name", UNSET)

        object_slug = d.pop("object_slug", UNSET)

        from_version = d.pop("from_version", UNSET)

        to_version = d.pop("to_version", UNSET)

        at = d.pop("at", UNSET)

        site_event_report_request_events_item = cls(
            kind=kind,
            object_name=object_name,
            object_slug=object_slug,
            from_version=from_version,
            to_version=to_version,
            at=at,
        )

        site_event_report_request_events_item.additional_properties = d
        return site_event_report_request_events_item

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
