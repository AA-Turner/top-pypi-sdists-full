from typing import TYPE_CHECKING, Any, Dict, List, Type, TypeVar, Union

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.get_principal_access_response_200_items_item_reasons_item import (
        GetPrincipalAccessResponse200ItemsItemReasonsItem,
    )


T = TypeVar("T", bound="GetPrincipalAccessResponse200ItemsItem")


@_attrs_define
class GetPrincipalAccessResponse200ItemsItem:
    """
    Attributes:
        kind (str):
        path (str):
        write (bool):
        reasons (List['GetPrincipalAccessResponse200ItemsItemReasonsItem']):
        blocked (Union[Unset, str]): why the caller cannot change the principal's own grant; set only where there is one
    """

    kind: str
    path: str
    write: bool
    reasons: List["GetPrincipalAccessResponse200ItemsItemReasonsItem"]
    blocked: Union[Unset, str] = UNSET
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        kind = self.kind
        path = self.path
        write = self.write
        reasons = []
        for reasons_item_data in self.reasons:
            reasons_item = reasons_item_data.to_dict()

            reasons.append(reasons_item)

        blocked = self.blocked

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "path": path,
                "write": write,
                "reasons": reasons,
            }
        )
        if blocked is not UNSET:
            field_dict["blocked"] = blocked

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        from ..models.get_principal_access_response_200_items_item_reasons_item import (
            GetPrincipalAccessResponse200ItemsItemReasonsItem,
        )

        d = src_dict.copy()
        kind = d.pop("kind")

        path = d.pop("path")

        write = d.pop("write")

        reasons = []
        _reasons = d.pop("reasons")
        for reasons_item_data in _reasons:
            reasons_item = GetPrincipalAccessResponse200ItemsItemReasonsItem.from_dict(reasons_item_data)

            reasons.append(reasons_item)

        blocked = d.pop("blocked", UNSET)

        get_principal_access_response_200_items_item = cls(
            kind=kind,
            path=path,
            write=write,
            reasons=reasons,
            blocked=blocked,
        )

        get_principal_access_response_200_items_item.additional_properties = d
        return get_principal_access_response_200_items_item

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
