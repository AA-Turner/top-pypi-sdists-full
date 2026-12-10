from typing import Any, Dict, List, Type, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="GetAppEmbedTokenByCustomPathResponse200TrustPrompt")


@_attrs_define
class GetAppEmbedTokenByCustomPathResponse200TrustPrompt:
    """Set when the app runs with this viewer's session and the viewer did not deploy its live version: 1.906.0 its code
    runs, or to open it isolated.

        Attributes:
            version (int): The live app version; an answer is remembered per version.
            deployed_by (str):
    """

    version: int
    deployed_by: str
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        version = self.version
        deployed_by = self.deployed_by

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "version": version,
                "deployed_by": deployed_by,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        d = src_dict.copy()
        version = d.pop("version")

        deployed_by = d.pop("deployed_by")

        get_app_embed_token_by_custom_path_response_200_trust_prompt = cls(
            version=version,
            deployed_by=deployed_by,
        )

        get_app_embed_token_by_custom_path_response_200_trust_prompt.additional_properties = d
        return get_app_embed_token_by_custom_path_response_200_trust_prompt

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
