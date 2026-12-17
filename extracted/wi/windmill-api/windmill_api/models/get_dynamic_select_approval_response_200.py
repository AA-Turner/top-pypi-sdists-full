from typing import Any, Dict, List, Type, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.get_dynamic_select_approval_response_200_language import GetDynamicSelectApprovalResponse200Language

T = TypeVar("T", bound="GetDynamicSelectApprovalResponse200")


@_attrs_define
class GetDynamicSelectApprovalResponse200:
    """
    Attributes:
        approved (bool):
        version (str): a script hash or flow version id, as a string
        author (str):
        language (GetDynamicSelectApprovalResponse200Language):
        code (str):
    """

    approved: bool
    version: str
    author: str
    language: GetDynamicSelectApprovalResponse200Language
    code: str
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        approved = self.approved
        version = self.version
        author = self.author
        language = self.language.value

        code = self.code

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "approved": approved,
                "version": version,
                "author": author,
                "language": language,
                "code": code,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        d = src_dict.copy()
        approved = d.pop("approved")

        version = d.pop("version")

        author = d.pop("author")

        language = GetDynamicSelectApprovalResponse200Language(d.pop("language"))

        code = d.pop("code")

        get_dynamic_select_approval_response_200 = cls(
            approved=approved,
            version=version,
            author=author,
            language=language,
            code=code,
        )

        get_dynamic_select_approval_response_200.additional_properties = d
        return get_dynamic_select_approval_response_200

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
