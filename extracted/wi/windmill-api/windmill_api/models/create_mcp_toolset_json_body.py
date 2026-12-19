from typing import Any, Dict, List, Type, TypeVar, Union, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="CreateMcpToolsetJsonBody")


@_attrs_define
class CreateMcpToolsetJsonBody:
    """
    Attributes:
        path (str):
        scripts (List[str]):
        flows (List[str]):
        summary (Union[Unset, str]):
        instructions (Union[Unset, str]):
        enabled (Union[Unset, bool]):
    """

    path: str
    scripts: List[str]
    flows: List[str]
    summary: Union[Unset, str] = UNSET
    instructions: Union[Unset, str] = UNSET
    enabled: Union[Unset, bool] = UNSET
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        path = self.path
        scripts = self.scripts

        flows = self.flows

        summary = self.summary
        instructions = self.instructions
        enabled = self.enabled

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "path": path,
                "scripts": scripts,
                "flows": flows,
            }
        )
        if summary is not UNSET:
            field_dict["summary"] = summary
        if instructions is not UNSET:
            field_dict["instructions"] = instructions
        if enabled is not UNSET:
            field_dict["enabled"] = enabled

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        d = src_dict.copy()
        path = d.pop("path")

        scripts = cast(List[str], d.pop("scripts"))

        flows = cast(List[str], d.pop("flows"))

        summary = d.pop("summary", UNSET)

        instructions = d.pop("instructions", UNSET)

        enabled = d.pop("enabled", UNSET)

        create_mcp_toolset_json_body = cls(
            path=path,
            scripts=scripts,
            flows=flows,
            summary=summary,
            instructions=instructions,
            enabled=enabled,
        )

        create_mcp_toolset_json_body.additional_properties = d
        return create_mcp_toolset_json_body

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
