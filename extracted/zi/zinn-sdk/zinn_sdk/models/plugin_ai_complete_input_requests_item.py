from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.plugin_ai_complete_input_requests_item_messages_item import (
        PluginAiCompleteInputRequestsItemMessagesItem,
    )
    from ..models.plugin_ai_complete_input_requests_item_schema_type_0 import (
        PluginAiCompleteInputRequestsItemSchemaType0,
    )


T = TypeVar("T", bound="PluginAiCompleteInputRequestsItem")


@_attrs_define
class PluginAiCompleteInputRequestsItem:
    """
    Attributes:
        messages (list[PluginAiCompleteInputRequestsItemMessagesItem]):
        id (str | Unset): Echoed back on the result.
        system (str | Unset):
        schema (None | PluginAiCompleteInputRequestsItemSchemaType0 | Unset): A JSON Schema with `type` object; the
            answer comes back as `data`.
        schema_name (str | Unset):  Default: 'answer'.
        max_tokens (int | Unset):  Default: 1024.
        temperature (str | Unset): 0 to 1. Default: '0.20'.
    """

    messages: list[PluginAiCompleteInputRequestsItemMessagesItem]
    id: str | Unset = UNSET
    system: str | Unset = UNSET
    schema: None | PluginAiCompleteInputRequestsItemSchemaType0 | Unset = UNSET
    schema_name: str | Unset = "answer"
    max_tokens: int | Unset = 1024
    temperature: str | Unset = "0.20"
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.plugin_ai_complete_input_requests_item_schema_type_0 import (
            PluginAiCompleteInputRequestsItemSchemaType0,  # noqa: PLC0415
        )

        messages = []
        for messages_item_data in self.messages:
            messages_item = messages_item_data.to_dict()
            messages.append(messages_item)

        id = self.id

        system = self.system

        schema: dict[str, Any] | None | Unset
        if isinstance(self.schema, Unset):
            schema = UNSET
        elif isinstance(self.schema, PluginAiCompleteInputRequestsItemSchemaType0):
            schema = self.schema.to_dict()
        else:
            schema = self.schema

        schema_name = self.schema_name

        max_tokens = self.max_tokens

        temperature = self.temperature

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "messages": messages,
            }
        )
        if id is not UNSET:
            field_dict["id"] = id
        if system is not UNSET:
            field_dict["system"] = system
        if schema is not UNSET:
            field_dict["schema"] = schema
        if schema_name is not UNSET:
            field_dict["schema_name"] = schema_name
        if max_tokens is not UNSET:
            field_dict["max_tokens"] = max_tokens
        if temperature is not UNSET:
            field_dict["temperature"] = temperature

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.plugin_ai_complete_input_requests_item_messages_item import (
            PluginAiCompleteInputRequestsItemMessagesItem,  # noqa: PLC0415
        )
        from ..models.plugin_ai_complete_input_requests_item_schema_type_0 import (
            PluginAiCompleteInputRequestsItemSchemaType0,  # noqa: PLC0415
        )

        d = dict(src_dict)
        messages = []
        _messages = d.pop("messages")
        for messages_item_data in _messages:
            messages_item = PluginAiCompleteInputRequestsItemMessagesItem.from_dict(messages_item_data)

            messages.append(messages_item)

        id = d.pop("id", UNSET)

        system = d.pop("system", UNSET)

        def _parse_schema(data: object) -> None | PluginAiCompleteInputRequestsItemSchemaType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                schema_type_0 = PluginAiCompleteInputRequestsItemSchemaType0.from_dict(data)

                return schema_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | PluginAiCompleteInputRequestsItemSchemaType0 | Unset, data)

        schema = _parse_schema(d.pop("schema", UNSET))

        schema_name = d.pop("schema_name", UNSET)

        max_tokens = d.pop("max_tokens", UNSET)

        temperature = d.pop("temperature", UNSET)

        plugin_ai_complete_input_requests_item = cls(
            messages=messages,
            id=id,
            system=system,
            schema=schema,
            schema_name=schema_name,
            max_tokens=max_tokens,
            temperature=temperature,
        )

        plugin_ai_complete_input_requests_item.additional_properties = d
        return plugin_ai_complete_input_requests_item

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
