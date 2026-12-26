from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_contact_profile_lists_item_status import EmailMarketingContactProfileListsItemStatus

T = TypeVar("T", bound="EmailMarketingContactProfileListsItem")


@_attrs_define
class EmailMarketingContactProfileListsItem:
    """
    Attributes:
        id (UUID):
        name (str):
        status (EmailMarketingContactProfileListsItemStatus):
        added_at (datetime.datetime):
        unsubscribed_at (datetime.datetime | None):
    """

    id: UUID
    name: str
    status: EmailMarketingContactProfileListsItemStatus
    added_at: datetime.datetime
    unsubscribed_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        status = self.status.value

        added_at = self.added_at.isoformat()

        unsubscribed_at: None | str
        if isinstance(self.unsubscribed_at, datetime.datetime):
            unsubscribed_at = self.unsubscribed_at.isoformat()
        else:
            unsubscribed_at = self.unsubscribed_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "status": status,
                "added_at": added_at,
                "unsubscribed_at": unsubscribed_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        status = EmailMarketingContactProfileListsItemStatus(d.pop("status"))

        added_at = datetime.datetime.fromisoformat(d.pop("added_at"))

        def _parse_unsubscribed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                unsubscribed_at_type_0 = datetime.datetime.fromisoformat(data)

                return unsubscribed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        unsubscribed_at = _parse_unsubscribed_at(d.pop("unsubscribed_at"))

        email_marketing_contact_profile_lists_item = cls(
            id=id,
            name=name,
            status=status,
            added_at=added_at,
            unsubscribed_at=unsubscribed_at,
        )

        email_marketing_contact_profile_lists_item.additional_properties = d
        return email_marketing_contact_profile_lists_item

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
