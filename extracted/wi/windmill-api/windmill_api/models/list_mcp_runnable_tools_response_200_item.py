from typing import TYPE_CHECKING, Any, Dict, List, Type, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.list_mcp_runnable_tools_response_200_item_parameters import (
        ListMcpRunnableToolsResponse200ItemParameters,
    )


T = TypeVar("T", bound="ListMcpRunnableToolsResponse200Item")


@_attrs_define
class ListMcpRunnableToolsResponse200Item:
    """
    Attributes:
        name (str):
        description (str):
        parameters (ListMcpRunnableToolsResponse200ItemParameters): The JSON Schema of its arguments.
    """

    name: str
    description: str
    parameters: "ListMcpRunnableToolsResponse200ItemParameters"
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        name = self.name
        description = self.description
        parameters = self.parameters.to_dict()

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "description": description,
                "parameters": parameters,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        from ..models.list_mcp_runnable_tools_response_200_item_parameters import (
            ListMcpRunnableToolsResponse200ItemParameters,
        )

        d = src_dict.copy()
        name = d.pop("name")

        description = d.pop("description")

        parameters = ListMcpRunnableToolsResponse200ItemParameters.from_dict(d.pop("parameters"))

        list_mcp_runnable_tools_response_200_item = cls(
            name=name,
            description=description,
            parameters=parameters,
        )

        list_mcp_runnable_tools_response_200_item.additional_properties = d
        return list_mcp_runnable_tools_response_200_item

    @property
    def additional_keys(self) -> List[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
