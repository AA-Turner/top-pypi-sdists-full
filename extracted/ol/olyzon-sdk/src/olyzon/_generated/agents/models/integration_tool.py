from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.integration_tool_input_schema import IntegrationToolInputSchema


T = TypeVar("T", bound="IntegrationTool")


@_attrs_define
class IntegrationTool:
    """A tool that fits, and what it takes.

    Attributes:
        slug (str): A tool of an integration, as Composio names it: `GMAIL_SEND_EMAIL`.
        toolkit (str): Its toolkit's slug.
        description (str | Unset):
        input_schema (IntegrationToolInputSchema | Unset): Its arguments, as a JSON Schema: partial when `fullSchema` is
            false.
        full_schema (bool | Unset): Whether `inputSchema` is whole.
    """

    slug: str
    toolkit: str
    description: str | Unset = UNSET
    input_schema: IntegrationToolInputSchema | Unset = UNSET
    full_schema: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.integration_tool_input_schema import IntegrationToolInputSchema  # noqa: PLC0415

        slug = self.slug

        toolkit = self.toolkit

        description = self.description

        input_schema: dict[str, Any] | Unset = UNSET
        if not isinstance(self.input_schema, Unset):
            input_schema = self.input_schema.to_dict()

        full_schema = self.full_schema

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "slug": slug,
                "toolkit": toolkit,
            }
        )
        if description is not UNSET:
            field_dict["description"] = description
        if input_schema is not UNSET:
            field_dict["inputSchema"] = input_schema
        if full_schema is not UNSET:
            field_dict["fullSchema"] = full_schema

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.integration_tool_input_schema import IntegrationToolInputSchema  # noqa: PLC0415

        d = dict(src_dict)
        slug = d.pop("slug")

        toolkit = d.pop("toolkit")

        description = d.pop("description", UNSET)

        _input_schema = d.pop("inputSchema", UNSET)
        input_schema: IntegrationToolInputSchema | Unset
        if isinstance(_input_schema, Unset):
            input_schema = UNSET
        else:
            input_schema = IntegrationToolInputSchema.from_dict(_input_schema)

        full_schema = d.pop("fullSchema", UNSET)

        integration_tool = cls(
            slug=slug,
            toolkit=toolkit,
            description=description,
            input_schema=input_schema,
            full_schema=full_schema,
        )

        integration_tool.additional_properties = d
        return integration_tool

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
