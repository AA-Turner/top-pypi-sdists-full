from typing import Any, Dict, List, Type, TypeVar, Union

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="BrowseAccessItemsResponse200ItemsItem")


@_attrs_define
class BrowseAccessItemsResponse200ItemsItem:
    """
    Attributes:
        kind (str):
        path (str):
        grant (Union[Unset, None, bool]):
        blocked (Union[Unset, str]): why the caller cannot change this grant
    """

    kind: str
    path: str
    grant: Union[Unset, None, bool] = UNSET
    blocked: Union[Unset, str] = UNSET
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        kind = self.kind
        path = self.path
        grant = self.grant
        blocked = self.blocked

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "path": path,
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
        kind = d.pop("kind")

        path = d.pop("path")

        grant = d.pop("grant", UNSET)

        blocked = d.pop("blocked", UNSET)

        browse_access_items_response_200_items_item = cls(
            kind=kind,
            path=path,
            grant=grant,
            blocked=blocked,
        )

        browse_access_items_response_200_items_item.additional_properties = d
        return browse_access_items_response_200_items_item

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
