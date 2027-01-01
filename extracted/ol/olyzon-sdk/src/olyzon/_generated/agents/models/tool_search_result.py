from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.integration_tool import IntegrationTool
    from ..models.tool_search_result_schemas import ToolSearchResultSchemas
    from ..models.toolkit_status import ToolkitStatus


T = TypeVar("T", bound="ToolSearchResult")


@_attrs_define
class ToolSearchResult:
    """The tools that fit a search, and how to go on.

    Attributes:
        tools (list[IntegrationTool]):
        toolkits (list[ToolkitStatus]):
        guidance (list[str]): What to do next: empty when every toolkit is connected.
        schemas (ToolSearchResultSchemas | Unset): The whole schemas of the tools whose `inputSchema` is partial, as
            Composio's `COMPOSIO_GET_TOOL_SCHEMAS` gives them.
    """

    tools: list[IntegrationTool]
    toolkits: list[ToolkitStatus]
    guidance: list[str]
    schemas: ToolSearchResultSchemas | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.integration_tool import IntegrationTool  # noqa: PLC0415
        from ..models.tool_search_result_schemas import ToolSearchResultSchemas  # noqa: PLC0415
        from ..models.toolkit_status import ToolkitStatus  # noqa: PLC0415

        tools = []
        for tools_item_data in self.tools:
            tools_item = tools_item_data.to_dict()
            tools.append(tools_item)

        toolkits = []
        for toolkits_item_data in self.toolkits:
            toolkits_item = toolkits_item_data.to_dict()
            toolkits.append(toolkits_item)

        guidance = self.guidance

        schemas: dict[str, Any] | Unset = UNSET
        if not isinstance(self.schemas, Unset):
            schemas = self.schemas.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "tools": tools,
                "toolkits": toolkits,
                "guidance": guidance,
            }
        )
        if schemas is not UNSET:
            field_dict["schemas"] = schemas

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.integration_tool import IntegrationTool  # noqa: PLC0415
        from ..models.tool_search_result_schemas import ToolSearchResultSchemas  # noqa: PLC0415
        from ..models.toolkit_status import ToolkitStatus  # noqa: PLC0415

        d = dict(src_dict)
        tools = []
        _tools = d.pop("tools")
        for tools_item_data in _tools:
            tools_item = IntegrationTool.from_dict(tools_item_data)

            tools.append(tools_item)

        toolkits = []
        _toolkits = d.pop("toolkits")
        for toolkits_item_data in _toolkits:
            toolkits_item = ToolkitStatus.from_dict(toolkits_item_data)

            toolkits.append(toolkits_item)

        guidance = cast(list[str], d.pop("guidance"))

        _schemas = d.pop("schemas", UNSET)
        schemas: ToolSearchResultSchemas | Unset
        if isinstance(_schemas, Unset):
            schemas = UNSET
        else:
            schemas = ToolSearchResultSchemas.from_dict(_schemas)

        tool_search_result = cls(
            tools=tools,
            toolkits=toolkits,
            guidance=guidance,
            schemas=schemas,
        )

        tool_search_result.additional_properties = d
        return tool_search_result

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
