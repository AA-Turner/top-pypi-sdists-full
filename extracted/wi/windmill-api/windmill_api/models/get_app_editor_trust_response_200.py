from typing import TYPE_CHECKING, Any, Dict, List, Type, TypeVar, Union

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.get_app_editor_trust_response_200_trust_prompt import GetAppEditorTrustResponse200TrustPrompt


T = TypeVar("T", bound="GetAppEditorTrustResponse200")


@_attrs_define
class GetAppEditorTrustResponse200:
    """
    Attributes:
        viewer_isolates (bool): Whether the app viewer renders this app isolated for the caller.
        viewer_email (str):
        trust_prompt (Union[Unset, GetAppEditorTrustResponse200TrustPrompt]): Set when the caller did not deploy the
            version, or on the cloud when they did and the app is not sandboxed. The answer is remembered per deployer,
            shared with the viewer's prompt; for a version of the caller's own, per version.
        version (Union[Unset, int]): The version this answer is about.
    """

    viewer_isolates: bool
    viewer_email: str
    trust_prompt: Union[Unset, "GetAppEditorTrustResponse200TrustPrompt"] = UNSET
    version: Union[Unset, int] = UNSET
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        viewer_isolates = self.viewer_isolates
        viewer_email = self.viewer_email
        trust_prompt: Union[Unset, Dict[str, Any]] = UNSET
        if not isinstance(self.trust_prompt, Unset):
            trust_prompt = self.trust_prompt.to_dict()

        version = self.version

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "viewer_isolates": viewer_isolates,
                "viewer_email": viewer_email,
            }
        )
        if trust_prompt is not UNSET:
            field_dict["trust_prompt"] = trust_prompt
        if version is not UNSET:
            field_dict["version"] = version

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        from ..models.get_app_editor_trust_response_200_trust_prompt import GetAppEditorTrustResponse200TrustPrompt

        d = src_dict.copy()
        viewer_isolates = d.pop("viewer_isolates")

        viewer_email = d.pop("viewer_email")

        _trust_prompt = d.pop("trust_prompt", UNSET)
        trust_prompt: Union[Unset, GetAppEditorTrustResponse200TrustPrompt]
        if isinstance(_trust_prompt, Unset):
            trust_prompt = UNSET
        else:
            trust_prompt = GetAppEditorTrustResponse200TrustPrompt.from_dict(_trust_prompt)

        version = d.pop("version", UNSET)

        get_app_editor_trust_response_200 = cls(
            viewer_isolates=viewer_isolates,
            viewer_email=viewer_email,
            trust_prompt=trust_prompt,
            version=version,
        )

        get_app_editor_trust_response_200.additional_properties = d
        return get_app_editor_trust_response_200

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
