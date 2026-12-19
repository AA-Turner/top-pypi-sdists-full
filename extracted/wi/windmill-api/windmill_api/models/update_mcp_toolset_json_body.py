from typing import Any, Dict, List, Type, TypeVar, Union, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="UpdateMcpToolsetJsonBody")


@_attrs_define
class UpdateMcpToolsetJsonBody:
    """
    Attributes:
        scripts (List[str]):
        flows (List[str]):
        enabled (bool):
        path (Union[Unset, str]):
        summary (Union[Unset, str]):
        instructions (Union[Unset, str]):
    """

    scripts: List[str]
    flows: List[str]
    enabled: bool
    path: Union[Unset, str] = UNSET
    summary: Union[Unset, str] = UNSET
    instructions: Union[Unset, str] = UNSET
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        scripts = self.scripts

        flows = self.flows

        enabled = self.enabled
        path = self.path
        summary = self.summary
        instructions = self.instructions

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "scripts": scripts,
                "flows": flows,
                "enabled": enabled,
            }
        )
        if path is not UNSET:
            field_dict["path"] = path
        if summary is not UNSET:
            field_dict["summary"] = summary
        if instructions is not UNSET:
            field_dict["instructions"] = instructions

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        d = src_dict.copy()
        scripts = cast(List[str], d.pop("scripts"))

        flows = cast(List[str], d.pop("flows"))

        enabled = d.pop("enabled")

        path = d.pop("path", UNSET)

        summary = d.pop("summary", UNSET)

        instructions = d.pop("instructions", UNSET)

        update_mcp_toolset_json_body = cls(
            scripts=scripts,
            flows=flows,
            enabled=enabled,
            path=path,
            summary=summary,
            instructions=instructions,
        )

        update_mcp_toolset_json_body.additional_properties = d
        return update_mcp_toolset_json_body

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
