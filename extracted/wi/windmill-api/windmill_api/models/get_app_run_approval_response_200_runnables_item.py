from typing import Any, Dict, List, Type, TypeVar, Union

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="GetAppRunApprovalResponse200RunnablesItem")


@_attrs_define
class GetAppRunApprovalResponse200RunnablesItem:
    """
    Attributes:
        kind (str): `inline`, or `script` or `flow` for a runnable the app's settings name by path
        name (str):
        path (Union[Unset, str]):
        language (Union[Unset, str]):
        content (Union[Unset, str]):
        hash_ (Union[Unset, str]): The version a script runnable is locked to.
        deployed_by (Union[Unset, str]): Who deployed the version of a runnable named by path that would run.
    """

    kind: str
    name: str
    path: Union[Unset, str] = UNSET
    language: Union[Unset, str] = UNSET
    content: Union[Unset, str] = UNSET
    hash_: Union[Unset, str] = UNSET
    deployed_by: Union[Unset, str] = UNSET
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        kind = self.kind
        name = self.name
        path = self.path
        language = self.language
        content = self.content
        hash_ = self.hash_
        deployed_by = self.deployed_by

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "name": name,
            }
        )
        if path is not UNSET:
            field_dict["path"] = path
        if language is not UNSET:
            field_dict["language"] = language
        if content is not UNSET:
            field_dict["content"] = content
        if hash_ is not UNSET:
            field_dict["hash"] = hash_
        if deployed_by is not UNSET:
            field_dict["deployed_by"] = deployed_by

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        d = src_dict.copy()
        kind = d.pop("kind")

        name = d.pop("name")

        path = d.pop("path", UNSET)

        language = d.pop("language", UNSET)

        content = d.pop("content", UNSET)

        hash_ = d.pop("hash", UNSET)

        deployed_by = d.pop("deployed_by", UNSET)

        get_app_run_approval_response_200_runnables_item = cls(
            kind=kind,
            name=name,
            path=path,
            language=language,
            content=content,
            hash_=hash_,
            deployed_by=deployed_by,
        )

        get_app_run_approval_response_200_runnables_item.additional_properties = d
        return get_app_run_approval_response_200_runnables_item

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
