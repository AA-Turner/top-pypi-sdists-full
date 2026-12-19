from typing import Any, Dict, List, Type, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="PreviewMcpToolsetToolsJsonBody")


@_attrs_define
class PreviewMcpToolsetToolsJsonBody:
    """
    Attributes:
        scripts (List[str]):
        flows (List[str]):
    """

    scripts: List[str]
    flows: List[str]
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        scripts = self.scripts

        flows = self.flows

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "scripts": scripts,
                "flows": flows,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        d = src_dict.copy()
        scripts = cast(List[str], d.pop("scripts"))

        flows = cast(List[str], d.pop("flows"))

        preview_mcp_toolset_tools_json_body = cls(
            scripts=scripts,
            flows=flows,
        )

        preview_mcp_toolset_tools_json_body.additional_properties = d
        return preview_mcp_toolset_tools_json_body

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
