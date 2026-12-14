from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SocialCompetitorIn")


@_attrs_define
class SocialCompetitorIn:
    """
    Attributes:
        connection_id (UUID): The workspace's own connection on that network.
        handle (str):
        org_id (UUID | Unset):
        own (bool | Unset):  Default: False.
    """

    connection_id: UUID
    handle: str
    org_id: UUID | Unset = UNSET
    own: bool | Unset = False
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connection_id = str(self.connection_id)

        handle = self.handle

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        own = self.own

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "handle": handle,
            }
        )
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if own is not UNSET:
            field_dict["own"] = own

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        handle = d.pop("handle")

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        own = d.pop("own", UNSET)

        social_competitor_in = cls(
            connection_id=connection_id,
            handle=handle,
            org_id=org_id,
            own=own,
        )

        social_competitor_in.additional_properties = d
        return social_competitor_in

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
