import datetime
from typing import TYPE_CHECKING, Any, Dict, List, Type, TypeVar, Union, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field
from dateutil.parser import isoparse

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.get_mcp_toolset_response_200_extra_perms import GetMcpToolsetResponse200ExtraPerms


T = TypeVar("T", bound="GetMcpToolsetResponse200")


@_attrs_define
class GetMcpToolsetResponse200:
    """
    Attributes:
        path (str):
        workspace_id (str):
        scripts (List[str]):
        flows (List[str]):
        enabled (bool):
        edited_by (str):
        email (str):
        edited_at (datetime.datetime):
        extra_perms (GetMcpToolsetResponse200ExtraPerms):
        summary (Union[Unset, str]):
        instructions (Union[Unset, str]):
    """

    path: str
    workspace_id: str
    scripts: List[str]
    flows: List[str]
    enabled: bool
    edited_by: str
    email: str
    edited_at: datetime.datetime
    extra_perms: "GetMcpToolsetResponse200ExtraPerms"
    summary: Union[Unset, str] = UNSET
    instructions: Union[Unset, str] = UNSET
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        path = self.path
        workspace_id = self.workspace_id
        scripts = self.scripts

        flows = self.flows

        enabled = self.enabled
        edited_by = self.edited_by
        email = self.email
        edited_at = self.edited_at.isoformat()

        extra_perms = self.extra_perms.to_dict()

        summary = self.summary
        instructions = self.instructions

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "path": path,
                "workspace_id": workspace_id,
                "scripts": scripts,
                "flows": flows,
                "enabled": enabled,
                "edited_by": edited_by,
                "email": email,
                "edited_at": edited_at,
                "extra_perms": extra_perms,
            }
        )
        if summary is not UNSET:
            field_dict["summary"] = summary
        if instructions is not UNSET:
            field_dict["instructions"] = instructions

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        from ..models.get_mcp_toolset_response_200_extra_perms import GetMcpToolsetResponse200ExtraPerms

        d = src_dict.copy()
        path = d.pop("path")

        workspace_id = d.pop("workspace_id")

        scripts = cast(List[str], d.pop("scripts"))

        flows = cast(List[str], d.pop("flows"))

        enabled = d.pop("enabled")

        edited_by = d.pop("edited_by")

        email = d.pop("email")

        edited_at = isoparse(d.pop("edited_at"))

        extra_perms = GetMcpToolsetResponse200ExtraPerms.from_dict(d.pop("extra_perms"))

        summary = d.pop("summary", UNSET)

        instructions = d.pop("instructions", UNSET)

        get_mcp_toolset_response_200 = cls(
            path=path,
            workspace_id=workspace_id,
            scripts=scripts,
            flows=flows,
            enabled=enabled,
            edited_by=edited_by,
            email=email,
            edited_at=edited_at,
            extra_perms=extra_perms,
            summary=summary,
            instructions=instructions,
        )

        get_mcp_toolset_response_200.additional_properties = d
        return get_mcp_toolset_response_200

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
