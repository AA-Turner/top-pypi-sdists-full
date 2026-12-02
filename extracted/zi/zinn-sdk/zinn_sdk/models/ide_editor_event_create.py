from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ide_editor_event_create_event import IdeEditorEventCreateEvent
from ..types import UNSET, Unset

T = TypeVar("T", bound="IdeEditorEventCreate")


@_attrs_define
class IdeEditorEventCreate:
    """One thing the customer did in the web editor.

    Attributes:
        event (IdeEditorEventCreateEvent): A closed set. The caller runs inside the cage being audited, so it names an
            event and the engine chooses the audit action — a log whose rows can be authored by their own subject is not an
            audit log.
        path (str | Unset): The file, relative to the site. Truncated to 512 characters.
        bytes_before (int | Unset): Size of the file before the write, so a truncation is visible in the log.
        bytes_after (int | Unset):
        version (str | Unset): Which kept version was restored, for a `file_restored` event.
    """

    event: IdeEditorEventCreateEvent
    path: str | Unset = UNSET
    bytes_before: int | Unset = UNSET
    bytes_after: int | Unset = UNSET
    version: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        event = self.event.value

        path = self.path

        bytes_before = self.bytes_before

        bytes_after = self.bytes_after

        version = self.version

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "event": event,
            }
        )
        if path is not UNSET:
            field_dict["path"] = path
        if bytes_before is not UNSET:
            field_dict["bytes_before"] = bytes_before
        if bytes_after is not UNSET:
            field_dict["bytes_after"] = bytes_after
        if version is not UNSET:
            field_dict["version"] = version

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        event = IdeEditorEventCreateEvent(d.pop("event"))

        path = d.pop("path", UNSET)

        bytes_before = d.pop("bytes_before", UNSET)

        bytes_after = d.pop("bytes_after", UNSET)

        version = d.pop("version", UNSET)

        ide_editor_event_create = cls(
            event=event,
            path=path,
            bytes_before=bytes_before,
            bytes_after=bytes_after,
            version=version,
        )

        ide_editor_event_create.additional_properties = d
        return ide_editor_event_create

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
