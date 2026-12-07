from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_region_move_dns_record_type_0_type import SiteRegionMoveDnsRecordType0Type

T = TypeVar("T", bound="SiteRegionMoveDnsRecordType0")


@_attrs_define
class SiteRegionMoveDnsRecordType0:
    """ANS-056: the one record the customer must set at their DNS host for a move whose DNS is held elsewhere; null for
    every other move. `value` is the new box's address, the same one the move waits to see on public DNS.
    `waiting_since` is set once the new copy is ready and the move waits; `seen_at` once public DNS answered it.

        Attributes:
            type_ (SiteRegionMoveDnsRecordType0Type):
            name (str):
            value (str):
            waiting_since (datetime.datetime | None):
            seen_at (datetime.datetime | None):
    """

    type_: SiteRegionMoveDnsRecordType0Type
    name: str
    value: str
    waiting_since: datetime.datetime | None
    seen_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        type_ = self.type_.value

        name = self.name

        value = self.value

        waiting_since: None | str
        if isinstance(self.waiting_since, datetime.datetime):
            waiting_since = self.waiting_since.isoformat()
        else:
            waiting_since = self.waiting_since

        seen_at: None | str
        if isinstance(self.seen_at, datetime.datetime):
            seen_at = self.seen_at.isoformat()
        else:
            seen_at = self.seen_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "type": type_,
                "name": name,
                "value": value,
                "waiting_since": waiting_since,
                "seen_at": seen_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        type_ = SiteRegionMoveDnsRecordType0Type(d.pop("type"))

        name = d.pop("name")

        value = d.pop("value")

        def _parse_waiting_since(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                waiting_since_type_0 = datetime.datetime.fromisoformat(data)

                return waiting_since_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        waiting_since = _parse_waiting_since(d.pop("waiting_since"))

        def _parse_seen_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                seen_at_type_0 = datetime.datetime.fromisoformat(data)

                return seen_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        seen_at = _parse_seen_at(d.pop("seen_at"))

        site_region_move_dns_record_type_0 = cls(
            type_=type_,
            name=name,
            value=value,
            waiting_since=waiting_since,
            seen_at=seen_at,
        )

        site_region_move_dns_record_type_0.additional_properties = d
        return site_region_move_dns_record_type_0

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
