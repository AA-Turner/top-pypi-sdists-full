from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ReceiveGitHubProjectsWebhookResponse202")


@_attrs_define
class ReceiveGitHubProjectsWebhookResponse202:
    """
    Attributes:
        accepted (bool):
        reason (str | Unset): Why a valid delivery was not acted on (`ping`, an unhandled event, an unlinked project).
        link_id (UUID | Unset):
        queued (bool | Unset):
    """

    accepted: bool
    reason: str | Unset = UNSET
    link_id: UUID | Unset = UNSET
    queued: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        accepted = self.accepted

        reason = self.reason

        link_id: str | Unset = UNSET
        if not isinstance(self.link_id, Unset):
            link_id = str(self.link_id)

        queued = self.queued

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "accepted": accepted,
            }
        )
        if reason is not UNSET:
            field_dict["reason"] = reason
        if link_id is not UNSET:
            field_dict["link_id"] = link_id
        if queued is not UNSET:
            field_dict["queued"] = queued

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        accepted = d.pop("accepted")

        reason = d.pop("reason", UNSET)

        _link_id = d.pop("link_id", UNSET)
        link_id: UUID | Unset
        if isinstance(_link_id, Unset):
            link_id = UNSET
        else:
            link_id = UUID(_link_id)

        queued = d.pop("queued", UNSET)

        receive_git_hub_projects_webhook_response_202 = cls(
            accepted=accepted,
            reason=reason,
            link_id=link_id,
            queued=queued,
        )

        receive_git_hub_projects_webhook_response_202.additional_properties = d
        return receive_git_hub_projects_webhook_response_202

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
