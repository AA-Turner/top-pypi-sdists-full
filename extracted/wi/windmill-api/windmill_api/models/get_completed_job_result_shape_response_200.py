from typing import TYPE_CHECKING, Any, Dict, List, Type, TypeVar, Union, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.get_completed_job_result_shape_response_200_items_item import (
        GetCompletedJobResultShapeResponse200ItemsItem,
    )


T = TypeVar("T", bound="GetCompletedJobResultShapeResponse200")


@_attrs_define
class GetCompletedJobResultShapeResponse200:
    """
    Attributes:
        type (str): the JSON type of the value (object, array, string, ...)
        length (int): characters in the value's JSON text
        keys (Union[Unset, List[str]]): up to 20 of the keys, for an object
        item_count (Union[Unset, int]): the number of elements, for a list
        items (Union[Unset, List['GetCompletedJobResultShapeResponse200ItemsItem']]): the first 100 elements, for a list
    """

    type: str
    length: int
    keys: Union[Unset, List[str]] = UNSET
    item_count: Union[Unset, int] = UNSET
    items: Union[Unset, List["GetCompletedJobResultShapeResponse200ItemsItem"]] = UNSET
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        type = self.type
        length = self.length
        keys: Union[Unset, List[str]] = UNSET
        if not isinstance(self.keys, Unset):
            keys = self.keys

        item_count = self.item_count
        items: Union[Unset, List[Dict[str, Any]]] = UNSET
        if not isinstance(self.items, Unset):
            items = []
            for items_item_data in self.items:
                items_item = items_item_data.to_dict()

                items.append(items_item)

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "type": type,
                "length": length,
            }
        )
        if keys is not UNSET:
            field_dict["keys"] = keys
        if item_count is not UNSET:
            field_dict["item_count"] = item_count
        if items is not UNSET:
            field_dict["items"] = items

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        from ..models.get_completed_job_result_shape_response_200_items_item import (
            GetCompletedJobResultShapeResponse200ItemsItem,
        )

        d = src_dict.copy()
        type = d.pop("type")

        length = d.pop("length")

        keys = cast(List[str], d.pop("keys", UNSET))

        item_count = d.pop("item_count", UNSET)

        items = []
        _items = d.pop("items", UNSET)
        for items_item_data in _items or []:
            items_item = GetCompletedJobResultShapeResponse200ItemsItem.from_dict(items_item_data)

            items.append(items_item)

        get_completed_job_result_shape_response_200 = cls(
            type=type,
            length=length,
            keys=keys,
            item_count=item_count,
            items=items,
        )

        get_completed_job_result_shape_response_200.additional_properties = d
        return get_completed_job_result_shape_response_200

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
