from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ide_chat_tool_offer_input_schema import IdeChatToolOfferInputSchema


T = TypeVar("T", bound="IdeChatToolOffer")


@_attrs_define
class IdeChatToolOffer:
    """One tool the editor is willing to run on the assistant's behalf.

    Attributes:
        name (str):
        input_schema (IdeChatToolOfferInputSchema): JSON Schema for the tool's arguments, as the MCP client reported it.
        description (str | Unset):
    """

    name: str
    input_schema: IdeChatToolOfferInputSchema
    description: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        input_schema = self.input_schema.to_dict()

        description = self.description

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "input_schema": input_schema,
            }
        )
        if description is not UNSET:
            field_dict["description"] = description

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ide_chat_tool_offer_input_schema import IdeChatToolOfferInputSchema  # noqa: PLC0415

        d = dict(src_dict)
        name = d.pop("name")

        input_schema = IdeChatToolOfferInputSchema.from_dict(d.pop("input_schema"))

        description = d.pop("description", UNSET)

        ide_chat_tool_offer = cls(
            name=name,
            input_schema=input_schema,
            description=description,
        )

        ide_chat_tool_offer.additional_properties = d
        return ide_chat_tool_offer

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
