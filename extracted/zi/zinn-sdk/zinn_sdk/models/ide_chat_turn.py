from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ide_assist_credit import IdeAssistCredit
    from ..models.ide_chat_tool_call import IdeChatToolCall


T = TypeVar("T", bound="IdeChatTurn")


@_attrs_define
class IdeChatTurn:
    """One turn back. Exactly one of `answer` and `tool_calls` is meaningful: a non-empty `tool_calls` means the
    conversation is unfinished and the editor must run them and come back.

        Attributes:
            answer (str): Empty when the assistant asked for tools instead. Never empty alongside an empty `tool_calls` —
                that is a `422` with its own sentence, because the call was paid for either way.
            tool_calls (list[IdeChatToolCall]):
            model (str):
            funding (str): Which purse ran it — the same value the AI page renders, from the same decision. The editor shows
                "your Zinn® credit" or "your own API key" beneath the answer.
            turns (int): How many turns of this conversation have already asked for tools, so the editor can stop a model
                that will not settle rather than paying for it indefinitely.
            credit (IdeAssistCredit): What the web editor shows beside its assistant: what is left to spend, and where the
                customer adds more. Read from the one AI meter every other surface uses — there is no second balance for the
                editor.
    """

    answer: str
    tool_calls: list[IdeChatToolCall]
    model: str
    funding: str
    turns: int
    credit: IdeAssistCredit
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        answer = self.answer

        tool_calls = []
        for tool_calls_item_data in self.tool_calls:
            tool_calls_item = tool_calls_item_data.to_dict()
            tool_calls.append(tool_calls_item)

        model = self.model

        funding = self.funding

        turns = self.turns

        credit = self.credit.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "answer": answer,
                "tool_calls": tool_calls,
                "model": model,
                "funding": funding,
                "turns": turns,
                "credit": credit,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ide_assist_credit import IdeAssistCredit  # noqa: PLC0415
        from ..models.ide_chat_tool_call import IdeChatToolCall  # noqa: PLC0415

        d = dict(src_dict)
        answer = d.pop("answer")

        tool_calls = []
        _tool_calls = d.pop("tool_calls")
        for tool_calls_item_data in _tool_calls:
            tool_calls_item = IdeChatToolCall.from_dict(tool_calls_item_data)

            tool_calls.append(tool_calls_item)

        model = d.pop("model")

        funding = d.pop("funding")

        turns = d.pop("turns")

        credit = IdeAssistCredit.from_dict(d.pop("credit"))

        ide_chat_turn = cls(
            answer=answer,
            tool_calls=tool_calls,
            model=model,
            funding=funding,
            turns=turns,
            credit=credit,
        )

        ide_chat_turn.additional_properties = d
        return ide_chat_turn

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
