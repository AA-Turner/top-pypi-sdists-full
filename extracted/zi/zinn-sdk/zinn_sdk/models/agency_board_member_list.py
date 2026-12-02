from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.agency_board_member import AgencyBoardMember
    from ..models.agency_board_pending_invitation import AgencyBoardPendingInvitation


T = TypeVar("T", bound="AgencyBoardMemberList")


@_attrs_define
class AgencyBoardMemberList:
    """
    Attributes:
        items (list[AgencyBoardMember]):
        pending_invitations (list[AgencyBoardPendingInvitation]):
    """

    items: list[AgencyBoardMember]
    pending_invitations: list[AgencyBoardPendingInvitation]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        pending_invitations = []
        for pending_invitations_item_data in self.pending_invitations:
            pending_invitations_item = pending_invitations_item_data.to_dict()
            pending_invitations.append(pending_invitations_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "items": items,
                "pending_invitations": pending_invitations,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.agency_board_member import AgencyBoardMember  # noqa: PLC0415
        from ..models.agency_board_pending_invitation import AgencyBoardPendingInvitation  # noqa: PLC0415

        d = dict(src_dict)
        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = AgencyBoardMember.from_dict(items_item_data)

            items.append(items_item)

        pending_invitations = []
        _pending_invitations = d.pop("pending_invitations")
        for pending_invitations_item_data in _pending_invitations:
            pending_invitations_item = AgencyBoardPendingInvitation.from_dict(pending_invitations_item_data)

            pending_invitations.append(pending_invitations_item)

        agency_board_member_list = cls(
            items=items,
            pending_invitations=pending_invitations,
        )

        agency_board_member_list.additional_properties = d
        return agency_board_member_list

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
