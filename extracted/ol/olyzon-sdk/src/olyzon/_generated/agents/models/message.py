from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.message_data import MessageData


T = TypeVar("T", bound="Message")


@_attrs_define
class Message:
    """An entry of a conversation's record, kept forever: a person's message
    (`person.message`), /compact (`person.compact`) or decisions on the
    agent's tool calls (`person.approved`), and the agent's turns
    (`turn.started`, `agent.text`, `agent.reasoning`, `agent.tool.called`,
    `agent.tool.ended`, `agent.compacted`, `agent.resource.failed`,
    `turn.ended`), each in the order
    written.

        Attributes:
            seq (int): Its position in the conversation's record, from 1.
            type_ (str): What it is, which says what `data` holds.
            data (MessageData): What it says: for `person.message`, `{ messageId, text }` (`""` for a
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
            created_at (datetime.datetime):
            turn_id (str | Unset): The turn whose line it records (`trn_`), for an entry of the agent's:
                with `n`, what tells a screen which of the turn's deltas it holds.
            n (int | Unset): The line of its turn it records, from 1.
    """

    seq: int
    type_: str
    data: MessageData
    created_at: datetime.datetime
    turn_id: str | Unset = UNSET
    n: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.message_data import MessageData  # noqa: PLC0415

        seq = self.seq

        type_ = self.type_

        data = self.data.to_dict()

        created_at = self.created_at.isoformat()

        turn_id = self.turn_id

        n = self.n

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "seq": seq,
                "type": type_,
                "data": data,
                "createdAt": created_at,
            }
        )
        if turn_id is not UNSET:
            field_dict["turnId"] = turn_id
        if n is not UNSET:
            field_dict["n"] = n

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.message_data import MessageData  # noqa: PLC0415

        d = dict(src_dict)
        seq = d.pop("seq")

        type_ = d.pop("type")

        data = MessageData.from_dict(d.pop("data"))

        created_at = datetime.datetime.fromisoformat(d.pop("createdAt"))

        turn_id = d.pop("turnId", UNSET)

        n = d.pop("n", UNSET)

        message = cls(
            seq=seq,
            type_=type_,
            data=data,
            created_at=created_at,
            turn_id=turn_id,
            n=n,
        )

        message.additional_properties = d
        return message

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
