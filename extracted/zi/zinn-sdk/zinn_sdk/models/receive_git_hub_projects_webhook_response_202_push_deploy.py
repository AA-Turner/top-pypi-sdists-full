from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.receive_git_hub_projects_webhook_response_202_push_deploy_skipped import (
        ReceiveGitHubProjectsWebhookResponse202PushDeploySkipped,
    )


T = TypeVar("T", bound="ReceiveGitHubProjectsWebhookResponse202PushDeploy")


@_attrs_define
class ReceiveGitHubProjectsWebhookResponse202PushDeploy:
    """On the `app` endpoint, a `push` event is Zinn® Deploy's: the apps whose latest build came from the pushed repository
    and branch, with push to deploy on, in an org holding this App installation, get a new build and deploy. `accepted`
    is true when at least one started.

        Attributes:
            reason (str): `ok`, or why nothing was looked at: `not_a_branch_push`, `no_installation`, `no_repository`,
                `no_app`, `not_json`.
            started (list[UUID]):
            skipped (ReceiveGitHubProjectsWebhookResponse202PushDeploySkipped): App id to why it was not built
                (`other_branch`, `not_installed_for_org`, `already_queued`, or a refusal code).
    """

    reason: str
    started: list[UUID]
    skipped: ReceiveGitHubProjectsWebhookResponse202PushDeploySkipped
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        reason = self.reason

        started = []
        for started_item_data in self.started:
            started_item = str(started_item_data)
            started.append(started_item)

        skipped = self.skipped.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "reason": reason,
                "started": started,
                "skipped": skipped,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.receive_git_hub_projects_webhook_response_202_push_deploy_skipped import (
            ReceiveGitHubProjectsWebhookResponse202PushDeploySkipped,  # noqa: PLC0415
        )

        d = dict(src_dict)
        reason = d.pop("reason")

        started = []
        _started = d.pop("started")
        for started_item_data in _started:
            started_item = UUID(started_item_data)

            started.append(started_item)

        skipped = ReceiveGitHubProjectsWebhookResponse202PushDeploySkipped.from_dict(d.pop("skipped"))

        receive_git_hub_projects_webhook_response_202_push_deploy = cls(
            reason=reason,
            started=started,
            skipped=skipped,
        )

        receive_git_hub_projects_webhook_response_202_push_deploy.additional_properties = d
        return receive_git_hub_projects_webhook_response_202_push_deploy

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
