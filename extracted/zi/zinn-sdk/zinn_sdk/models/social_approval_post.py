from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.social_approval_post_approval_state import SocialApprovalPostApprovalState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.social_approval_post_history_item import SocialApprovalPostHistoryItem
    from ..models.social_approval_post_variants_item import SocialApprovalPostVariantsItem


T = TypeVar("T", bound="SocialApprovalPost")


@_attrs_define
class SocialApprovalPost:
    """
    Attributes:
        id (UUID):
        body (str):
        approval_state (SocialApprovalPostApprovalState):
        approvals (int): Approvals in the current round.
        needed (int):
        needs_person (bool): A YouTube post is waiting. Only a person signed in to the account can release it; an API
            key, an AI agent or a client link alone cannot.
        variants (list[SocialApprovalPostVariantsItem]):
        history (list[SocialApprovalPostHistoryItem]):
        link (str | Unset):
        created_at (datetime.datetime | Unset):
    """

    id: UUID
    body: str
    approval_state: SocialApprovalPostApprovalState
    approvals: int
    needed: int
    needs_person: bool
    variants: list[SocialApprovalPostVariantsItem]
    history: list[SocialApprovalPostHistoryItem]
    link: str | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        body = self.body

        approval_state = self.approval_state.value

        approvals = self.approvals

        needed = self.needed

        needs_person = self.needs_person

        variants = []
        for variants_item_data in self.variants:
            variants_item = variants_item_data.to_dict()
            variants.append(variants_item)

        history = []
        for history_item_data in self.history:
            history_item = history_item_data.to_dict()
            history.append(history_item)

        link = self.link

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "body": body,
                "approval_state": approval_state,
                "approvals": approvals,
                "needed": needed,
                "needs_person": needs_person,
                "variants": variants,
                "history": history,
            }
        )
        if link is not UNSET:
            field_dict["link"] = link
        if created_at is not UNSET:
            field_dict["created_at"] = created_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.social_approval_post_history_item import SocialApprovalPostHistoryItem  # noqa: PLC0415
        from ..models.social_approval_post_variants_item import SocialApprovalPostVariantsItem  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        body = d.pop("body")

        approval_state = SocialApprovalPostApprovalState(d.pop("approval_state"))

        approvals = d.pop("approvals")

        needed = d.pop("needed")

        needs_person = d.pop("needs_person")

        variants = []
        _variants = d.pop("variants")
        for variants_item_data in _variants:
            variants_item = SocialApprovalPostVariantsItem.from_dict(variants_item_data)

            variants.append(variants_item)

        history = []
        _history = d.pop("history")
        for history_item_data in _history:
            history_item = SocialApprovalPostHistoryItem.from_dict(history_item_data)

            history.append(history_item)

        link = d.pop("link", UNSET)

        _created_at = d.pop("created_at", UNSET)
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        social_approval_post = cls(
            id=id,
            body=body,
            approval_state=approval_state,
            approvals=approvals,
            needed=needed,
            needs_person=needs_person,
            variants=variants,
            history=history,
            link=link,
            created_at=created_at,
        )

        social_approval_post.additional_properties = d
        return social_approval_post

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
