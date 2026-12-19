from typing import TYPE_CHECKING, Any, Dict, List, Type, TypeVar, Union, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.list_linked_drafts_json_body_flow import ListLinkedDraftsJsonBodyFlow


T = TypeVar("T", bound="ListLinkedDraftsJsonBody")


@_attrs_define
class ListLinkedDraftsJsonBody:
    """
    Attributes:
        flow (Union[Unset, ListLinkedDraftsJsonBodyFlow]):
        scripts (Union[Unset, List[str]]): workspace scripts a runnable names by path
    """

    flow: Union[Unset, "ListLinkedDraftsJsonBodyFlow"] = UNSET
    scripts: Union[Unset, List[str]] = UNSET
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        flow: Union[Unset, Dict[str, Any]] = UNSET
        if not isinstance(self.flow, Unset):
            flow = self.flow.to_dict()

        scripts: Union[Unset, List[str]] = UNSET
        if not isinstance(self.scripts, Unset):
            scripts = self.scripts

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if flow is not UNSET:
            field_dict["flow"] = flow
        if scripts is not UNSET:
            field_dict["scripts"] = scripts

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        from ..models.list_linked_drafts_json_body_flow import ListLinkedDraftsJsonBodyFlow

        d = src_dict.copy()
        _flow = d.pop("flow", UNSET)
        flow: Union[Unset, ListLinkedDraftsJsonBodyFlow]
        if isinstance(_flow, Unset):
            flow = UNSET
        else:
            flow = ListLinkedDraftsJsonBodyFlow.from_dict(_flow)

        scripts = cast(List[str], d.pop("scripts", UNSET))

        list_linked_drafts_json_body = cls(
            flow=flow,
            scripts=scripts,
        )

        list_linked_drafts_json_body.additional_properties = d
        return list_linked_drafts_json_body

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
