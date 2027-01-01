from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.conversation_delta_type import ConversationDeltaType
from ..types import UNSET, Unset

T = TypeVar("T", bound="ConversationDelta")


@_attrs_define
class ConversationDelta:
    """A piece of what the running turn `turnId` is writing, before its part is
    recorded (docs/adr/0018): the agent's text (`text`), its reasoning
    (`reasoning`), a tool call's input as the model writes it (`tool.input`,
    JSON in pieces) or a tool's partial result (`tool.result`). A part's
    pieces come in order and end with its record entry (`agent.text`,
    `agent.reasoning`, `agent.tool.called`, `agent.tool.ended`), which holds
    it whole: a screen drops the pieces it shows once that entry comes, and a
    part a turn leaves unfinished (cancelled, failed, lost) never ends.

        Attributes:
            turn_id (str): The turn writing it (`trn_`).
            n (int): Its line in the turn, from 1: a part's pieces come in order of `n`.
            type_ (ConversationDeltaType): What it is a piece of.
            text (str): The piece of text: the agent's, its reasoning's, a tool call's input or a tool's result.
            tool_use_id (str | Unset): The tool call it belongs to, for `tool.input` and `tool.result`.
            name (str | Unset): The tool called, for `tool.input`.
    """

    turn_id: str
    n: int
    type_: ConversationDeltaType
    text: str
    tool_use_id: str | Unset = UNSET
    name: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        turn_id = self.turn_id

        n = self.n

        type_ = self.type_.value

        text = self.text

        tool_use_id = self.tool_use_id

        name = self.name

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "turnId": turn_id,
                "n": n,
                "type": type_,
                "text": text,
            }
        )
        if tool_use_id is not UNSET:
            field_dict["toolUseId"] = tool_use_id
        if name is not UNSET:
            field_dict["name"] = name

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        turn_id = d.pop("turnId")

        n = d.pop("n")

        type_ = ConversationDeltaType(d.pop("type"))

        text = d.pop("text")

        tool_use_id = d.pop("toolUseId", UNSET)

        name = d.pop("name", UNSET)

        conversation_delta = cls(
            turn_id=turn_id,
            n=n,
            type_=type_,
            text=text,
            tool_use_id=tool_use_id,
            name=name,
        )

        conversation_delta.additional_properties = d
        return conversation_delta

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
