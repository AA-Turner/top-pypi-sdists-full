from typing import Any, Dict, List, Type, TypeVar, Union

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="GetAppEmbedTokenByCustomPathResponse200TrustPrompt")


@_attrs_define
class GetAppEmbedTokenByCustomPathResponse200TrustPrompt:
    """Set when the app runs with this viewer's session and the viewer did not deploy its live version (on the cloud, also
    when they did): the viewer is asked before its code runs, or to open it isolated.

        Attributes:
            version (int): The live app version.
            deployed_by (str):
            works_isolated (bool): The app's code shows no use of what only the page's origin gives: the viewer opens it
                isolated without asking.
            deployer_key (Union[Unset, str]): The deploying member's account, which a reused username never repeats; an
                answer is remembered under it. Absent when that account is gone or disabled, or is the viewer's own, and the
                answer is then kept for this version.
            deployed_by_viewer (Union[Unset, bool]): The version is attributed to the viewer (asked about on the cloud
                only); the answer then holds for this version.
    """

    version: int
    deployed_by: str
    works_isolated: bool
    deployer_key: Union[Unset, str] = UNSET
    deployed_by_viewer: Union[Unset, bool] = UNSET
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        version = self.version
        deployed_by = self.deployed_by
        works_isolated = self.works_isolated
        deployer_key = self.deployer_key
        deployed_by_viewer = self.deployed_by_viewer

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "version": version,
                "deployed_by": deployed_by,
                "works_isolated": works_isolated,
            }
        )
        if deployer_key is not UNSET:
            field_dict["deployer_key"] = deployer_key
        if deployed_by_viewer is not UNSET:
            field_dict["deployed_by_viewer"] = deployed_by_viewer

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        d = src_dict.copy()
        version = d.pop("version")

        deployed_by = d.pop("deployed_by")

        works_isolated = d.pop("works_isolated")

        deployer_key = d.pop("deployer_key", UNSET)

        deployed_by_viewer = d.pop("deployed_by_viewer", UNSET)

        get_app_embed_token_by_custom_path_response_200_trust_prompt = cls(
            version=version,
            deployed_by=deployed_by,
            works_isolated=works_isolated,
            deployer_key=deployer_key,
            deployed_by_viewer=deployed_by_viewer,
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
