from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_call_number_status import AdsCallNumberStatus

T = TypeVar("T", bound="AdsCallNumber")


@_attrs_define
class AdsCallNumber:
    """One Zinn® tracking number (bought from our voice vendor) forwarding to the customer's own number (za-160). Prices in
    USD micros.

        Attributes:
            id (UUID):
            connection_id (UUID):
            name (str):
            phone_number (str):
            country (str):
            forward_to (str): Where calls are forwarded; `""` = forwarding switched off (calls refused unanswered).
            status (AdsCallNumberStatus):
            monthly_usd_micros (int):
            paid_through (datetime.datetime | None):
            suspended_at (datetime.datetime | None):
            calls (int):
            refused_calls (int):
            ordered_at (datetime.datetime | None):
            released_at (datetime.datetime | None):
    """

    id: UUID
    connection_id: UUID
    name: str
    phone_number: str
    country: str
    forward_to: str
    status: AdsCallNumberStatus
    monthly_usd_micros: int
    paid_through: datetime.datetime | None
    suspended_at: datetime.datetime | None
    calls: int
    refused_calls: int
    ordered_at: datetime.datetime | None
    released_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        connection_id = str(self.connection_id)

        name = self.name

        phone_number = self.phone_number

        country = self.country

        forward_to = self.forward_to

        status = self.status.value

        monthly_usd_micros = self.monthly_usd_micros

        paid_through: None | str
        if isinstance(self.paid_through, datetime.datetime):
            paid_through = self.paid_through.isoformat()
        else:
            paid_through = self.paid_through

        suspended_at: None | str
        if isinstance(self.suspended_at, datetime.datetime):
            suspended_at = self.suspended_at.isoformat()
        else:
            suspended_at = self.suspended_at

        calls = self.calls

        refused_calls = self.refused_calls

        ordered_at: None | str
        if isinstance(self.ordered_at, datetime.datetime):
            ordered_at = self.ordered_at.isoformat()
        else:
            ordered_at = self.ordered_at

        released_at: None | str
        if isinstance(self.released_at, datetime.datetime):
            released_at = self.released_at.isoformat()
        else:
            released_at = self.released_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "connection_id": connection_id,
                "name": name,
                "phone_number": phone_number,
                "country": country,
                "forward_to": forward_to,
                "status": status,
                "monthly_usd_micros": monthly_usd_micros,
                "paid_through": paid_through,
                "suspended_at": suspended_at,
                "calls": calls,
                "refused_calls": refused_calls,
                "ordered_at": ordered_at,
                "released_at": released_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        connection_id = UUID(d.pop("connection_id"))

        name = d.pop("name")

        phone_number = d.pop("phone_number")

        country = d.pop("country")

        forward_to = d.pop("forward_to")

        status = AdsCallNumberStatus(d.pop("status"))

        monthly_usd_micros = d.pop("monthly_usd_micros")

        def _parse_paid_through(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                paid_through_type_0 = datetime.datetime.fromisoformat(data)

                return paid_through_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        paid_through = _parse_paid_through(d.pop("paid_through"))

        def _parse_suspended_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                suspended_at_type_0 = datetime.datetime.fromisoformat(data)

                return suspended_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        suspended_at = _parse_suspended_at(d.pop("suspended_at"))

        calls = d.pop("calls")

        refused_calls = d.pop("refused_calls")

        def _parse_ordered_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ordered_at_type_0 = datetime.datetime.fromisoformat(data)

                return ordered_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        ordered_at = _parse_ordered_at(d.pop("ordered_at"))

        def _parse_released_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                released_at_type_0 = datetime.datetime.fromisoformat(data)

                return released_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        released_at = _parse_released_at(d.pop("released_at"))

        ads_call_number = cls(
            id=id,
            connection_id=connection_id,
            name=name,
            phone_number=phone_number,
            country=country,
            forward_to=forward_to,
            status=status,
            monthly_usd_micros=monthly_usd_micros,
            paid_through=paid_through,
            suspended_at=suspended_at,
            calls=calls,
            refused_calls=refused_calls,
            ordered_at=ordered_at,
            released_at=released_at,
        )

        ads_call_number.additional_properties = d
        return ads_call_number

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
