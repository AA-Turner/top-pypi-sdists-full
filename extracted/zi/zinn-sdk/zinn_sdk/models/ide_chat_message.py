from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ide_chat_message_role import IdeChatMessageRole
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ide_chat_message_tool_results_item import IdeChatMessageToolResultsItem
    from ..models.ide_chat_tool_call import IdeChatToolCall


T = TypeVar("T", bound="IdeChatMessage")


@_attrs_define
class IdeChatMessage:
    """One turn of the editor's conversation. Authored inside the customer's own hosting jail, so it is data: the role is
    mapped to a closed set and anything unrecognised becomes `user`, never `assistant`.

        Attributes:
            role (IdeChatMessageRole | Unset):
            text (str | Unset):
            tool_calls (list[IdeChatToolCall] | Unset): An assistant turn being replayed with the tools it asked for.
                Providers match a result to a call by `id` and reject a result whose call they never saw, so a transcript that
                drops these cannot be continued.
            tool_results (list[IdeChatMessageToolResultsItem] | Unset): What the editor got back from running them.
    """

    role: IdeChatMessageRole | Unset = UNSET
    text: str | Unset = UNSET
    tool_calls: list[IdeChatToolCall] | Unset = UNSET
    tool_results: list[IdeChatMessageToolResultsItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        role: str | Unset = UNSET
        if not isinstance(self.role, Unset):
            role = self.role.value

        text = self.text

        tool_calls: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.tool_calls, Unset):
            tool_calls = []
            for tool_calls_item_data in self.tool_calls:
                tool_calls_item = tool_calls_item_data.to_dict()
                tool_calls.append(tool_calls_item)

        tool_results: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.tool_results, Unset):
            tool_results = []
            for tool_results_item_data in self.tool_results:
                tool_results_item = tool_results_item_data.to_dict()
                tool_results.append(tool_results_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if role is not UNSET:
            field_dict["role"] = role
        if text is not UNSET:
            field_dict["text"] = text
        if tool_calls is not UNSET:
            field_dict["tool_calls"] = tool_calls
        if tool_results is not UNSET:
            field_dict["tool_results"] = tool_results

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ide_chat_message_tool_results_item import IdeChatMessageToolResultsItem  # noqa: PLC0415
        from ..models.ide_chat_tool_call import IdeChatToolCall  # noqa: PLC0415

        d = dict(src_dict)
        _role = d.pop("role", UNSET)
        role: IdeChatMessageRole | Unset
        if isinstance(_role, Unset):
            role = UNSET
        else:
            role = IdeChatMessageRole(_role)

        text = d.pop("text", UNSET)

        _tool_calls = d.pop("tool_calls", UNSET)
        tool_calls: list[IdeChatToolCall] | Unset = UNSET
        if _tool_calls is not UNSET:
            tool_calls = []
            for tool_calls_item_data in _tool_calls:
                tool_calls_item = IdeChatToolCall.from_dict(tool_calls_item_data)

                tool_calls.append(tool_calls_item)

        _tool_results = d.pop("tool_results", UNSET)
        tool_results: list[IdeChatMessageToolResultsItem] | Unset = UNSET
        if _tool_results is not UNSET:
            tool_results = []
            for tool_results_item_data in _tool_results:
                tool_results_item = IdeChatMessageToolResultsItem.from_dict(tool_results_item_data)

                tool_results.append(tool_results_item)

        ide_chat_message = cls(
            role=role,
            text=text,
            tool_calls=tool_calls,
            tool_results=tool_results,
        )

        ide_chat_message.additional_properties = d
        return ide_chat_message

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
