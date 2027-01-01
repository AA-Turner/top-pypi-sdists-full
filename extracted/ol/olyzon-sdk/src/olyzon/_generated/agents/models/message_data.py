from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="MessageData")


@_attrs_define
class MessageData:
    """What it says: for `person.message`, `{ messageId, text }` (`""` for a
    message of files alone), the `files` it carries (`MessageFile`s), the
    `mentions` it opens (`Mention`s; absent when they were skipped), and
    the `scheduleId` of the schedule whose firing sent it, when one did. For
    `person.compact`, `{ messageId, instructions }` and the `resources` it
    mentions (`{ kind, id, access }`, a file without `access`). For `agent.resource.failed`,
    `{ messageId, kind, id, error }`: what that message mentions could not
    be opened when the agent read it. For `turn.ended`, `{ status }`, and when
    it is `waiting`, the `questions` to answer and the `approvals` to decide,
    `{ toolUseId, tool, input, question? }` each: with a `question`, plain
    text of several lines saying what the call would do, a screen shows it
    rather than the input, and offers no `always`.

    """

    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        message_data = cls()

        message_data.additional_properties = d
        return message_data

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
