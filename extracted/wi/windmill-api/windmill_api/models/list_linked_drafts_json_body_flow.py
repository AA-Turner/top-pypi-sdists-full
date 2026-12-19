from typing import TYPE_CHECKING, Any, Dict, List, Type, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.list_linked_drafts_json_body_flow_value import ListLinkedDraftsJsonBodyFlowValue


T = TypeVar("T", bound="ListLinkedDraftsJsonBodyFlow")


@_attrs_define
class ListLinkedDraftsJsonBodyFlow:
    """
    Attributes:
        value (ListLinkedDraftsJsonBodyFlowValue): The flow structure containing modules and optional
            preprocessor/failure handlers
    """

    value: "ListLinkedDraftsJsonBodyFlowValue"
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        value = self.value.to_dict()

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "value": value,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        from ..models.list_linked_drafts_json_body_flow_value import ListLinkedDraftsJsonBodyFlowValue

        d = src_dict.copy()
        value = ListLinkedDraftsJsonBodyFlowValue.from_dict(d.pop("value"))

        list_linked_drafts_json_body_flow = cls(
            value=value,
        )

        list_linked_drafts_json_body_flow.additional_properties = d
        return list_linked_drafts_json_body_flow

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
