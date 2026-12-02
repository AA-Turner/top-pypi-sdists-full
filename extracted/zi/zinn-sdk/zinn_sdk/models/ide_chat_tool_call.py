from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ide_chat_tool_call_arguments import IdeChatToolCallArguments


T = TypeVar("T", bound="IdeChatToolCall")


@_attrs_define
class IdeChatToolCall:
    """The assistant asking the editor to run one tool. **A request, never something that has happened** — nothing on the
    engine side runs a tool, and there is deliberately no `result` field here for it to have put one in.

        Attributes:
            id (str): The provider's correlation handle. Echo it on the matching result.
            name (str):
            arguments (IdeChatToolCallArguments):
    """

    id: str
    name: str
    arguments: IdeChatToolCallArguments
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        name = self.name

        arguments = self.arguments.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "arguments": arguments,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ide_chat_tool_call_arguments import IdeChatToolCallArguments  # noqa: PLC0415

        d = dict(src_dict)
        id = d.pop("id")

        name = d.pop("name")

        arguments = IdeChatToolCallArguments.from_dict(d.pop("arguments"))

        ide_chat_tool_call = cls(
            id=id,
            name=name,
            arguments=arguments,
        )

        ide_chat_tool_call.additional_properties = d
        return ide_chat_tool_call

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
