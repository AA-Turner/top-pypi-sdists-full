from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminOrgSummary")


@_attrs_define
class AdminOrgSummary:
    """One organization as the staff merge directory sees it.

    Attributes:
        id (UUID):
        name (str):
        type_ (str): `customer`, `reseller`, `staff` — or empty, which is a real value on this estate and is passed
            through rather than guessed at.
        status (str):
        member_count (int):
        parent_org_id (None | Unset | UUID):
    """

    id: UUID
    name: str
    type_: str
    status: str
    member_count: int
    parent_org_id: None | Unset | UUID = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        type_ = self.type_

        status = self.status

        member_count = self.member_count

        parent_org_id: None | str | Unset
        if isinstance(self.parent_org_id, Unset):
            parent_org_id = UNSET
        elif isinstance(self.parent_org_id, UUID):
            parent_org_id = str(self.parent_org_id)
        else:
            parent_org_id = self.parent_org_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "type": type_,
                "status": status,
                "member_count": member_count,
            }
        )
        if parent_org_id is not UNSET:
            field_dict["parent_org_id"] = parent_org_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        type_ = d.pop("type")

        status = d.pop("status")

        member_count = d.pop("member_count")

        def _parse_parent_org_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                parent_org_id_type_0 = UUID(data)

                return parent_org_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        parent_org_id = _parse_parent_org_id(d.pop("parent_org_id", UNSET))

        admin_org_summary = cls(
            id=id,
            name=name,
            type_=type_,
            status=status,
            member_count=member_count,
            parent_org_id=parent_org_id,
        )

        admin_org_summary.additional_properties = d
        return admin_org_summary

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
