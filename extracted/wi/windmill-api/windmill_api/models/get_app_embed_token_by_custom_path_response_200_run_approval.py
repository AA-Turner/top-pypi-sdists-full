from typing import Any, Dict, List, Type, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="GetAppEmbedTokenByCustomPathResponse200RunApproval")


@_attrs_define
class GetAppEmbedTokenByCustomPathResponse200RunApproval:
    """Set when the app's runnables run as this viewer (Viewer mode, or a raw app's frontend SDK token) and the viewer has
    yet to approve its live version. Read the details and approve through `apps/run_approval`; runs are refused until
    then.

        Attributes:
            version (int):
            settings_digest (str):
            deployed_by (str):
    """

    version: int
    settings_digest: str
    deployed_by: str
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        version = self.version
        settings_digest = self.settings_digest
        deployed_by = self.deployed_by

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "version": version,
                "settings_digest": settings_digest,
                "deployed_by": deployed_by,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        d = src_dict.copy()
        version = d.pop("version")

        settings_digest = d.pop("settings_digest")

        deployed_by = d.pop("deployed_by")

        get_app_embed_token_by_custom_path_response_200_run_approval = cls(
            version=version,
            settings_digest=settings_digest,
            deployed_by=deployed_by,
        )

        get_app_embed_token_by_custom_path_response_200_run_approval.additional_properties = d
        return get_app_embed_token_by_custom_path_response_200_run_approval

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
