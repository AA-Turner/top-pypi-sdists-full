from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.aged_domain import AgedDomain


T = TypeVar("T", bound="ListDomainAlertMatchesResponse200MatchesItem")


@_attrs_define
class ListDomainAlertMatchesResponse200MatchesItem:
    """
    Attributes:
        notified_at (datetime.datetime | None):
        price_minor_when_told (int):
        domain (AgedDomain):
        available (bool):
    """

    notified_at: datetime.datetime | None
    price_minor_when_told: int
    domain: AgedDomain
    available: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        notified_at: None | str
        if isinstance(self.notified_at, datetime.datetime):
            notified_at = self.notified_at.isoformat()
        else:
            notified_at = self.notified_at

        price_minor_when_told = self.price_minor_when_told

        domain = self.domain.to_dict()

        available = self.available

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "notified_at": notified_at,
                "price_minor_when_told": price_minor_when_told,
                "domain": domain,
                "available": available,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.aged_domain import AgedDomain  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_notified_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                notified_at_type_0 = datetime.datetime.fromisoformat(data)

                return notified_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        notified_at = _parse_notified_at(d.pop("notified_at"))

        price_minor_when_told = d.pop("price_minor_when_told")

        domain = AgedDomain.from_dict(d.pop("domain"))

        available = d.pop("available")

        list_domain_alert_matches_response_200_matches_item = cls(
            notified_at=notified_at,
            price_minor_when_told=price_minor_when_told,
            domain=domain,
            available=available,
        )

        list_domain_alert_matches_response_200_matches_item.additional_properties = d
        return list_domain_alert_matches_response_200_matches_item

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
