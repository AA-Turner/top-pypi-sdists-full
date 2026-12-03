from typing import Any, Dict, List, Type, TypeVar, Union

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="BrowseAccessFoldersResponse200Item")


@_attrs_define
class BrowseAccessFoldersResponse200Item:
    """
    Attributes:
        name (str):
        target_owner (bool):
        grant (Union[Unset, None, bool]): the principal's entry in the folder's extra_perms; absent when none, false for
            read, true for write
        blocked (Union[Unset, str]): why the caller cannot change this grant
    """

    name: str
    target_owner: bool
    grant: Union[Unset, None, bool] = UNSET
    blocked: Union[Unset, str] = UNSET
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        name = self.name
        target_owner = self.target_owner
        grant = self.grant
        blocked = self.blocked

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "target_owner": target_owner,
            }
        )
        if grant is not UNSET:
            field_dict["grant"] = grant
        if blocked is not UNSET:
            field_dict["blocked"] = blocked

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        d = src_dict.copy()
        name = d.pop("name")

        target_owner = d.pop("target_owner")

        grant = d.pop("grant", UNSET)

        blocked = d.pop("blocked", UNSET)

        browse_access_folders_response_200_item = cls(
            name=name,
            target_owner=target_owner,
            grant=grant,
            blocked=blocked,
        )

        browse_access_folders_response_200_item.additional_properties = d
        return browse_access_folders_response_200_item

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
