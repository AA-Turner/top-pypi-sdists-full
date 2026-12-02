from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ide_chat_message import IdeChatMessage
    from ..models.ide_chat_tool_offer import IdeChatToolOffer


T = TypeVar("T", bound="IdeChatAsk")


@_attrs_define
class IdeChatAsk:
    """One turn of the editor's chat, with the tools the editor can run.

    Attributes:
        messages (list[IdeChatMessage]): The conversation so far. The engine is stateless, so the whole transcript
            arrives on every call and the caller bounds it.
        tools (list[IdeChatToolOffer] | Unset): What the editor can run — its MCP servers' tools and any the customer's
            own extensions contribute. Bounded and coerced on arrival; a malformed entry is dropped rather than offered,
            because a tool never offered cannot be called.
        path (str | Unset): The file the customer is looking at, if any.
        context (str | Unset): That file's contents, truncated to the assistant's context cap.
        model (str | Unset): A model from `/ide-assist/models`. Omit for the automatic choice, which is the cheapest
            priced model the organisation can run.
    """

    messages: list[IdeChatMessage]
    tools: list[IdeChatToolOffer] | Unset = UNSET
    path: str | Unset = UNSET
    context: str | Unset = UNSET
    model: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        messages = []
        for messages_item_data in self.messages:
            messages_item = messages_item_data.to_dict()
            messages.append(messages_item)

        tools: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.tools, Unset):
            tools = []
            for tools_item_data in self.tools:
                tools_item = tools_item_data.to_dict()
                tools.append(tools_item)

        path = self.path

        context = self.context

        model = self.model

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "messages": messages,
            }
        )
        if tools is not UNSET:
            field_dict["tools"] = tools
        if path is not UNSET:
            field_dict["path"] = path
        if context is not UNSET:
            field_dict["context"] = context
        if model is not UNSET:
            field_dict["model"] = model

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ide_chat_message import IdeChatMessage  # noqa: PLC0415
        from ..models.ide_chat_tool_offer import IdeChatToolOffer  # noqa: PLC0415

        d = dict(src_dict)
        messages = []
        _messages = d.pop("messages")
        for messages_item_data in _messages:
            messages_item = IdeChatMessage.from_dict(messages_item_data)

            messages.append(messages_item)

        _tools = d.pop("tools", UNSET)
        tools: list[IdeChatToolOffer] | Unset = UNSET
        if _tools is not UNSET:
            tools = []
            for tools_item_data in _tools:
                tools_item = IdeChatToolOffer.from_dict(tools_item_data)

                tools.append(tools_item)

        path = d.pop("path", UNSET)

        context = d.pop("context", UNSET)

        model = d.pop("model", UNSET)

        ide_chat_ask = cls(
            messages=messages,
            tools=tools,
            path=path,
            context=context,
            model=model,
        )

        ide_chat_ask.additional_properties = d
        return ide_chat_ask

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
