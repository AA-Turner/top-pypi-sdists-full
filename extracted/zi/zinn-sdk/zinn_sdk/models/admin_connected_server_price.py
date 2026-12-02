from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminConnectedServerPrice")


@_attrs_define
class AdminConnectedServerPrice:
    """
    Attributes:
        id (UUID):
        currency (str):
        version (int):
        amount_minor (int): Monthly fee for one connected server after the first, integer minor units, NET.
        active (bool):
        live (bool): This is the row the next connected server in this currency is quoted.
        created_at (datetime.datetime | None):
    """

    id: UUID
    currency: str
    version: int
    amount_minor: int
    active: bool
    live: bool
    created_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        currency = self.currency

        version = self.version

        amount_minor = self.amount_minor

        active = self.active

        live = self.live

        created_at: None | str
        if isinstance(self.created_at, datetime.datetime):
            created_at = self.created_at.isoformat()
        else:
            created_at = self.created_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "currency": currency,
                "version": version,
                "amount_minor": amount_minor,
                "active": active,
                "live": live,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        currency = d.pop("currency")

        version = d.pop("version")

        amount_minor = d.pop("amount_minor")

        active = d.pop("active")

        live = d.pop("live")

        def _parse_created_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                created_at_type_0 = datetime.datetime.fromisoformat(data)

                return created_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        created_at = _parse_created_at(d.pop("created_at"))

        admin_connected_server_price = cls(
            id=id,
            currency=currency,
            version=version,
            amount_minor=amount_minor,
            active=active,
            live=live,
            created_at=created_at,
        )

        admin_connected_server_price.additional_properties = d
        return admin_connected_server_price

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
