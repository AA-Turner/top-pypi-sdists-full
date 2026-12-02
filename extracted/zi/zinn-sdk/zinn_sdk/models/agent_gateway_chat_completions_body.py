from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.agent_gateway_chat_completions_body_messages_item import AgentGatewayChatCompletionsBodyMessagesItem
    from ..models.agent_gateway_chat_completions_body_tools_item import AgentGatewayChatCompletionsBodyToolsItem


T = TypeVar("T", bound="AgentGatewayChatCompletionsBody")


@_attrs_define
class AgentGatewayChatCompletionsBody:
    """
    Attributes:
        messages (list[AgentGatewayChatCompletionsBodyMessagesItem]):
        model (str | Unset):  Default: 'zinn-default'.
        tools (list[AgentGatewayChatCompletionsBodyToolsItem] | Unset):
        tool_choice (Any | Unset):
        max_tokens (int | Unset):
        max_completion_tokens (int | Unset):
        temperature (float | Unset):
        stream (bool | Unset):  Default: False.
    """

    messages: list[AgentGatewayChatCompletionsBodyMessagesItem]
    model: str | Unset = "zinn-default"
    tools: list[AgentGatewayChatCompletionsBodyToolsItem] | Unset = UNSET
    tool_choice: Any | Unset = UNSET
    max_tokens: int | Unset = UNSET
    max_completion_tokens: int | Unset = UNSET
    temperature: float | Unset = UNSET
    stream: bool | Unset = False
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        messages = []
        for messages_item_data in self.messages:
            messages_item = messages_item_data.to_dict()
            messages.append(messages_item)

        model = self.model

        tools: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.tools, Unset):
            tools = []
            for tools_item_data in self.tools:
                tools_item = tools_item_data.to_dict()
                tools.append(tools_item)

        tool_choice = self.tool_choice

        max_tokens = self.max_tokens

        max_completion_tokens = self.max_completion_tokens

        temperature = self.temperature

        stream = self.stream

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "messages": messages,
            }
        )
        if model is not UNSET:
            field_dict["model"] = model
        if tools is not UNSET:
            field_dict["tools"] = tools
        if tool_choice is not UNSET:
            field_dict["tool_choice"] = tool_choice
        if max_tokens is not UNSET:
            field_dict["max_tokens"] = max_tokens
        if max_completion_tokens is not UNSET:
            field_dict["max_completion_tokens"] = max_completion_tokens
        if temperature is not UNSET:
            field_dict["temperature"] = temperature
        if stream is not UNSET:
            field_dict["stream"] = stream

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.agent_gateway_chat_completions_body_messages_item import (
            AgentGatewayChatCompletionsBodyMessagesItem,  # noqa: PLC0415
        )
        from ..models.agent_gateway_chat_completions_body_tools_item import AgentGatewayChatCompletionsBodyToolsItem  # noqa: PLC0415

        d = dict(src_dict)
        messages = []
        _messages = d.pop("messages")
        for messages_item_data in _messages:
            messages_item = AgentGatewayChatCompletionsBodyMessagesItem.from_dict(messages_item_data)

            messages.append(messages_item)

        model = d.pop("model", UNSET)

        _tools = d.pop("tools", UNSET)
        tools: list[AgentGatewayChatCompletionsBodyToolsItem] | Unset = UNSET
        if _tools is not UNSET:
            tools = []
            for tools_item_data in _tools:
                tools_item = AgentGatewayChatCompletionsBodyToolsItem.from_dict(tools_item_data)

                tools.append(tools_item)

        tool_choice = d.pop("tool_choice", UNSET)

        max_tokens = d.pop("max_tokens", UNSET)

        max_completion_tokens = d.pop("max_completion_tokens", UNSET)

        temperature = d.pop("temperature", UNSET)

        stream = d.pop("stream", UNSET)

        agent_gateway_chat_completions_body = cls(
            messages=messages,
            model=model,
            tools=tools,
            tool_choice=tool_choice,
            max_tokens=max_tokens,
            max_completion_tokens=max_completion_tokens,
            temperature=temperature,
            stream=stream,
        )

        agent_gateway_chat_completions_body.additional_properties = d
        return agent_gateway_chat_completions_body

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
