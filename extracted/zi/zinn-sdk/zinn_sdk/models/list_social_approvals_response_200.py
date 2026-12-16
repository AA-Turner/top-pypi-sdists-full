from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.social_approval_post import SocialApprovalPost


T = TypeVar("T", bound="ListSocialApprovalsResponse200")


@_attrs_define
class ListSocialApprovalsResponse200:
    """
    Attributes:
        org_id (UUID):
        steps (int):
        pending (list[SocialApprovalPost]):
        rejected (list[SocialApprovalPost]):
    """

    org_id: UUID
    steps: int
    pending: list[SocialApprovalPost]
    rejected: list[SocialApprovalPost]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        org_id = str(self.org_id)

        steps = self.steps

        pending = []
        for pending_item_data in self.pending:
            pending_item = pending_item_data.to_dict()
            pending.append(pending_item)

        rejected = []
        for rejected_item_data in self.rejected:
            rejected_item = rejected_item_data.to_dict()
            rejected.append(rejected_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "org_id": org_id,
                "steps": steps,
                "pending": pending,
                "rejected": rejected,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.social_approval_post import SocialApprovalPost  # noqa: PLC0415

        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        steps = d.pop("steps")

        pending = []
        _pending = d.pop("pending")
        for pending_item_data in _pending:
            pending_item = SocialApprovalPost.from_dict(pending_item_data)

            pending.append(pending_item)

        rejected = []
        _rejected = d.pop("rejected")
        for rejected_item_data in _rejected:
            rejected_item = SocialApprovalPost.from_dict(rejected_item_data)

            rejected.append(rejected_item)

        list_social_approvals_response_200 = cls(
            org_id=org_id,
            steps=steps,
            pending=pending,
            rejected=rejected,
        )

        list_social_approvals_response_200.additional_properties = d
        return list_social_approvals_response_200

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
