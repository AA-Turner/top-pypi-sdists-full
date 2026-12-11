from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="OrgMemberSecurityListDataItem")


@_attrs_define
class OrgMemberSecurityListDataItem:
    """
    Attributes:
        user_id (UUID):
        two_step (bool | None):
        last_active (datetime.datetime | None):
    """

    user_id: UUID
    two_step: bool | None
    last_active: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        user_id = str(self.user_id)

        two_step: bool | None
        two_step = self.two_step

        last_active: None | str
        if isinstance(self.last_active, datetime.datetime):
            last_active = self.last_active.isoformat()
        else:
            last_active = self.last_active

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "user_id": user_id,
                "two_step": two_step,
                "last_active": last_active,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        user_id = UUID(d.pop("user_id"))

        def _parse_two_step(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        two_step = _parse_two_step(d.pop("two_step"))

        def _parse_last_active(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_active_type_0 = datetime.datetime.fromisoformat(data)

                return last_active_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_active = _parse_last_active(d.pop("last_active"))

        org_member_security_list_data_item = cls(
            user_id=user_id,
            two_step=two_step,
            last_active=last_active,
        )

        org_member_security_list_data_item.additional_properties = d
        return org_member_security_list_data_item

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
