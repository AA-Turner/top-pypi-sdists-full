from typing import Any, Dict, List, Type, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.approve_dynamic_select_json_body_runnable_kind import ApproveDynamicSelectJsonBodyRunnableKind

T = TypeVar("T", bound="ApproveDynamicSelectJsonBody")


@_attrs_define
class ApproveDynamicSelectJsonBody:
    """
    Attributes:
        path (str):
        runnable_kind (ApproveDynamicSelectJsonBodyRunnableKind):
        version (str): the version read from getDynamicSelectApproval
    """

    path: str
    runnable_kind: ApproveDynamicSelectJsonBodyRunnableKind
    version: str
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        path = self.path
        runnable_kind = self.runnable_kind.value

        version = self.version

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "path": path,
                "runnable_kind": runnable_kind,
                "version": version,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        d = src_dict.copy()
        path = d.pop("path")

        runnable_kind = ApproveDynamicSelectJsonBodyRunnableKind(d.pop("runnable_kind"))

        version = d.pop("version")

        approve_dynamic_select_json_body = cls(
            path=path,
            runnable_kind=runnable_kind,
            version=version,
        )

        approve_dynamic_select_json_body.additional_properties = d
        return approve_dynamic_select_json_body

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
