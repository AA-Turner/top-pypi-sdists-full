from __future__ import annotations

# Python internals
from collections.abc import Mapping
from typing import Any, Self, TypeVar

# Other libraries
from attrs import define as _attrs_define, field as _attrs_field

T = TypeVar("T", bound="IssueDataplaneTokenWorkspaceResponse")


@_attrs_define
class IssueDataplaneTokenWorkspaceResponse:
    """
    Attributes:
        expires_at (int): Unix timestamp (seconds) when the token expires. Clients should refresh before this moment.
        token (str): Data plane token; send it as `Authorization: Bearer <token>`.
    """

    expires_at: int
    token: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        expires_at = self.expires_at

        token = self.token

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "expires_at": expires_at,
                "token": token,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        d = dict(src_dict)
        expires_at = d.pop("expires_at")

        token = d.pop("token")

        issue_dataplane_token_workspace_response = cls(
            expires_at=expires_at,
            token=token,
        )

        issue_dataplane_token_workspace_response.additional_properties = d
        return issue_dataplane_token_workspace_response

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
