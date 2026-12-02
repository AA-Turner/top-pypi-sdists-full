from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.join_pbs_library_team_response_201_role import JoinPbsLibraryTeamResponse201Role

if TYPE_CHECKING:
    from ..models.pbs_library_team import PbsLibraryTeam


T = TypeVar("T", bound="JoinPbsLibraryTeamResponse201")


@_attrs_define
class JoinPbsLibraryTeamResponse201:
    """
    Attributes:
        token (str):
        expires_at (datetime.datetime):
        team (PbsLibraryTeam):
        role (JoinPbsLibraryTeamResponse201Role):
    """

    token: str
    expires_at: datetime.datetime
    team: PbsLibraryTeam
    role: JoinPbsLibraryTeamResponse201Role
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        token = self.token

        expires_at = self.expires_at.isoformat()

        team = self.team.to_dict()

        role = self.role.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "token": token,
                "expires_at": expires_at,
                "team": team,
                "role": role,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.pbs_library_team import PbsLibraryTeam  # noqa: PLC0415

        d = dict(src_dict)
        token = d.pop("token")

        expires_at = datetime.datetime.fromisoformat(d.pop("expires_at"))

        team = PbsLibraryTeam.from_dict(d.pop("team"))

        role = JoinPbsLibraryTeamResponse201Role(d.pop("role"))

        join_pbs_library_team_response_201 = cls(
            token=token,
            expires_at=expires_at,
            team=team,
            role=role,
        )

        join_pbs_library_team_response_201.additional_properties = d
        return join_pbs_library_team_response_201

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
