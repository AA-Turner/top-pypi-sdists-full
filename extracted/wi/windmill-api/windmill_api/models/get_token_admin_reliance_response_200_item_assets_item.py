from typing import Any, Dict, List, Type, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="GetTokenAdminRelianceResponse200ItemAssetsItem")


@_attrs_define
class GetTokenAdminRelianceResponse200ItemAssetsItem:
    """
    Attributes:
        runnable_kind (str):
        runnable_path (str):
        kind (str):
        path (str):
    """

    runnable_kind: str
    runnable_path: str
    kind: str
    path: str
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        runnable_kind = self.runnable_kind
        runnable_path = self.runnable_path
        kind = self.kind
        path = self.path

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "runnable_kind": runnable_kind,
                "runnable_path": runnable_path,
                "kind": kind,
                "path": path,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        d = src_dict.copy()
        runnable_kind = d.pop("runnable_kind")

        runnable_path = d.pop("runnable_path")

        kind = d.pop("kind")

        path = d.pop("path")

        get_token_admin_reliance_response_200_item_assets_item = cls(
            runnable_kind=runnable_kind,
            runnable_path=runnable_path,
            kind=kind,
            path=path,
        )

        get_token_admin_reliance_response_200_item_assets_item.additional_properties = d
        return get_token_admin_reliance_response_200_item_assets_item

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
