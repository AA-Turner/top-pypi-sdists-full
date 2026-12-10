from typing import Any, Dict, List, Type, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.hub_access_list_additional_property import HubAccessListAdditionalProperty

T = TypeVar("T", bound="HubAccessList")


@_attrs_define
class HubAccessList:
    """Hub integrations (lowercased) with the level allowed. The `*` key sets the level of every integration the list does
    not name, those the Hub adds later included; without it, they get nothing. A key may not contain `/`.

    """

    additional_properties: Dict[str, HubAccessListAdditionalProperty] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        field_dict: Dict[str, Any] = {}
        for prop_name, prop in self.additional_properties.items():
            field_dict[prop_name] = prop.value

        field_dict.update({})

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        d = src_dict.copy()
        hub_access_list = cls()

        additional_properties = {}
        for prop_name, prop_dict in d.items():
            additional_property = HubAccessListAdditionalProperty(prop_dict)

            additional_properties[prop_name] = additional_property

        hub_access_list.additional_properties = additional_properties
        return hub_access_list

    @property
    def additional_keys(self) -> List[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> HubAccessListAdditionalProperty:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: HubAccessListAdditionalProperty) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
