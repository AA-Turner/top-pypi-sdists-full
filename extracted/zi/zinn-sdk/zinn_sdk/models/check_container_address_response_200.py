from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.check_container_address_response_200_reason_type_1 import CheckContainerAddressResponse200ReasonType1
from ..models.check_container_address_response_200_reason_type_2_type_1 import (
    CheckContainerAddressResponse200ReasonType2Type1,
)
from ..models.check_container_address_response_200_reason_type_3_type_1 import (
    CheckContainerAddressResponse200ReasonType3Type1,
)

T = TypeVar("T", bound="CheckContainerAddressResponse200")


@_attrs_define
class CheckContainerAddressResponse200:
    """
    Attributes:
        name (str):
        host (str):
        available (bool):
        reason (CheckContainerAddressResponse200ReasonType1 | CheckContainerAddressResponse200ReasonType2Type1 |
            CheckContainerAddressResponse200ReasonType3Type1 | None):
        message (None | str):
        next_change_at (datetime.datetime | None):
    """

    name: str
    host: str
    available: bool
    reason: (
        CheckContainerAddressResponse200ReasonType1
        | CheckContainerAddressResponse200ReasonType2Type1
        | CheckContainerAddressResponse200ReasonType3Type1
        | None
    )
    message: None | str
    next_change_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        host = self.host

        available = self.available

        reason: None | str
        if isinstance(self.reason, CheckContainerAddressResponse200ReasonType1):
            reason = self.reason.value
        elif isinstance(self.reason, CheckContainerAddressResponse200ReasonType2Type1):
            reason = self.reason.value
        elif isinstance(self.reason, CheckContainerAddressResponse200ReasonType3Type1):
            reason = self.reason.value
        else:
            reason = self.reason

        message: None | str
        message = self.message

        next_change_at: None | str
        if isinstance(self.next_change_at, datetime.datetime):
            next_change_at = self.next_change_at.isoformat()
        else:
            next_change_at = self.next_change_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "host": host,
                "available": available,
                "reason": reason,
                "message": message,
                "next_change_at": next_change_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        host = d.pop("host")

        available = d.pop("available")

        def _parse_reason(
            data: object,
        ) -> (
            CheckContainerAddressResponse200ReasonType1
            | CheckContainerAddressResponse200ReasonType2Type1
            | CheckContainerAddressResponse200ReasonType3Type1
            | None
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reason_type_1 = CheckContainerAddressResponse200ReasonType1(data)

                return reason_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reason_type_2_type_1 = CheckContainerAddressResponse200ReasonType2Type1(data)

                return reason_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reason_type_3_type_1 = CheckContainerAddressResponse200ReasonType3Type1(data)

                return reason_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                CheckContainerAddressResponse200ReasonType1
                | CheckContainerAddressResponse200ReasonType2Type1
                | CheckContainerAddressResponse200ReasonType3Type1
                | None,
                data,
            )

        reason = _parse_reason(d.pop("reason"))

        def _parse_message(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        message = _parse_message(d.pop("message"))

        def _parse_next_change_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                next_change_at_type_0 = datetime.datetime.fromisoformat(data)

                return next_change_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        next_change_at = _parse_next_change_at(d.pop("next_change_at"))

        check_container_address_response_200 = cls(
            name=name,
            host=host,
            available=available,
            reason=reason,
            message=message,
            next_change_at=next_change_at,
        )

        check_container_address_response_200.additional_properties = d
        return check_container_address_response_200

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
