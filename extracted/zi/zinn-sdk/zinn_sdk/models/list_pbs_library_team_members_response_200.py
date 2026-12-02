from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.pbs_library_team_member import PbsLibraryTeamMember


T = TypeVar("T", bound="ListPbsLibraryTeamMembersResponse200")


@_attrs_define
class ListPbsLibraryTeamMembersResponse200:
    """
    Attributes:
        members (list[PbsLibraryTeamMember]):
    """

    members: list[PbsLibraryTeamMember]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        members = []
        for members_item_data in self.members:
            members_item = members_item_data.to_dict()
            members.append(members_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "members": members,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.pbs_library_team_member import PbsLibraryTeamMember  # noqa: PLC0415

        d = dict(src_dict)
        members = []
        _members = d.pop("members")
        for members_item_data in _members:
            members_item = PbsLibraryTeamMember.from_dict(members_item_data)

            members.append(members_item)

        list_pbs_library_team_members_response_200 = cls(
            members=members,
        )

        list_pbs_library_team_members_response_200.additional_properties = d
        return list_pbs_library_team_members_response_200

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
