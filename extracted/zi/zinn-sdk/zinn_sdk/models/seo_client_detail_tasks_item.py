from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SeoClientDetailTasksItem")


@_attrs_define
class SeoClientDetailTasksItem:
    """
    Attributes:
        id (UUID):
        kind (str):
        key (str):
        due_on (datetime.date):
        client_mailed_at (datetime.datetime | None | Unset): When the client was e-mailed this payment reminder; null
            when not.
    """

    id: UUID
    kind: str
    key: str
    due_on: datetime.date
    client_mailed_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        kind = self.kind

        key = self.key

        due_on = self.due_on.isoformat()

        client_mailed_at: None | str | Unset
        if isinstance(self.client_mailed_at, Unset):
            client_mailed_at = UNSET
        elif isinstance(self.client_mailed_at, datetime.datetime):
            client_mailed_at = self.client_mailed_at.isoformat()
        else:
            client_mailed_at = self.client_mailed_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "key": key,
                "due_on": due_on,
            }
        )
        if client_mailed_at is not UNSET:
            field_dict["client_mailed_at"] = client_mailed_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = d.pop("kind")

        key = d.pop("key")

        due_on = datetime.date.fromisoformat(d.pop("due_on"))

        def _parse_client_mailed_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                client_mailed_at_type_0 = datetime.datetime.fromisoformat(data)

                return client_mailed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        client_mailed_at = _parse_client_mailed_at(d.pop("client_mailed_at", UNSET))

        seo_client_detail_tasks_item = cls(
            id=id,
            kind=kind,
            key=key,
            due_on=due_on,
            client_mailed_at=client_mailed_at,
        )

        seo_client_detail_tasks_item.additional_properties = d
        return seo_client_detail_tasks_item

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
