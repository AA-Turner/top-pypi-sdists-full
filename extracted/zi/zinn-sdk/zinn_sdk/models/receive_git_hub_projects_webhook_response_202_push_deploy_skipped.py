from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ReceiveGitHubProjectsWebhookResponse202PushDeploySkipped")


@_attrs_define
class ReceiveGitHubProjectsWebhookResponse202PushDeploySkipped:
    """App id to why it was not built (`other_branch`, `not_installed_for_org`, `already_queued`, or a refusal code)."""

    additional_properties: dict[str, str] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        receive_git_hub_projects_webhook_response_202_push_deploy_skipped = cls()

        receive_git_hub_projects_webhook_response_202_push_deploy_skipped.additional_properties = d
        return receive_git_hub_projects_webhook_response_202_push_deploy_skipped

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> str:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: str) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
