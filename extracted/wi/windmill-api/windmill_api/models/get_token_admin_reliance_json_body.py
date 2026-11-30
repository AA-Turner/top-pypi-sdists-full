from typing import Any, Dict, List, Type, TypeVar, Union, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="GetTokenAdminRelianceJsonBody")


@_attrs_define
class GetTokenAdminRelianceJsonBody:
    """
    Attributes:
        workspace_ids (Union[Unset, List[str]]):
        scopes (Union[Unset, List[str]]):
        read_only (Union[Unset, bool]):
    """

    workspace_ids: Union[Unset, List[str]] = UNSET
    scopes: Union[Unset, List[str]] = UNSET
    read_only: Union[Unset, bool] = UNSET
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        workspace_ids: Union[Unset, List[str]] = UNSET
        if not isinstance(self.workspace_ids, Unset):
            workspace_ids = self.workspace_ids

        scopes: Union[Unset, List[str]] = UNSET
        if not isinstance(self.scopes, Unset):
            scopes = self.scopes

        read_only = self.read_only

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if workspace_ids is not UNSET:
            field_dict["workspace_ids"] = workspace_ids
        if scopes is not UNSET:
            field_dict["scopes"] = scopes
        if read_only is not UNSET:
            field_dict["read_only"] = read_only

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        d = src_dict.copy()
        workspace_ids = cast(List[str], d.pop("workspace_ids", UNSET))

        scopes = cast(List[str], d.pop("scopes", UNSET))

        read_only = d.pop("read_only", UNSET)

        get_token_admin_reliance_json_body = cls(
            workspace_ids=workspace_ids,
            scopes=scopes,
            read_only=read_only,
        )

        get_token_admin_reliance_json_body.additional_properties = d
        return get_token_admin_reliance_json_body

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
