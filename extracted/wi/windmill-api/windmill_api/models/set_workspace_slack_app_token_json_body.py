from typing import Any, Dict, List, Type, TypeVar, Union

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SetWorkspaceSlackAppTokenJsonBody")


@_attrs_define
class SetWorkspaceSlackAppTokenJsonBody:
    """
    Attributes:
        slack_app_token (Union[Unset, None, str]):
    """

    slack_app_token: Union[Unset, None, str] = UNSET
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        slack_app_token = self.slack_app_token

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if slack_app_token is not UNSET:
            field_dict["slack_app_token"] = slack_app_token

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        d = src_dict.copy()
        slack_app_token = d.pop("slack_app_token", UNSET)

        set_workspace_slack_app_token_json_body = cls(
            slack_app_token=slack_app_token,
        )

        set_workspace_slack_app_token_json_body.additional_properties = d
        return set_workspace_slack_app_token_json_body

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
