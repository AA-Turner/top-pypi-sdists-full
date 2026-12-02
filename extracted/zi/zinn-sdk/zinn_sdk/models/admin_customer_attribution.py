from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_customer_attribution_first import AdminCustomerAttributionFirst
    from ..models.admin_customer_attribution_last import AdminCustomerAttributionLast


T = TypeVar("T", bound="AdminCustomerAttribution")


@_attrs_define
class AdminCustomerAttribution:
    """Where the customer came from (BHWTRACK, 2026-11-03): the FIRST touch, written once and never overwritten (what
    brought them to us), and the LAST touch, replaced on every recorded campaign visit (what brought them back to buy).
    Each touch is the allow-listed set the attribution capture keeps - `utm_source`, `utm_medium`, `utm_campaign`,
    `utm_term`, `utm_content`, the click ids (`gclid`, `gbraid`, `wbraid`, `fbclid`, `ttclid`, `msclkid`, `twclid`,
    `oppref`), `ref`, `landing_page` (host + path), `referrer_host`, `zd_vid`, `entry`. An empty object with a null time
    means no touch was recorded (an account created by staff, a partner or an import), which is not the same as a direct
    visit.

        Attributes:
            first (AdminCustomerAttributionFirst):
            first_at (datetime.datetime | None):
            last (AdminCustomerAttributionLast):
            last_at (datetime.datetime | None):
    """

    first: AdminCustomerAttributionFirst
    first_at: datetime.datetime | None
    last: AdminCustomerAttributionLast
    last_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        first = self.first.to_dict()

        first_at: None | str
        if isinstance(self.first_at, datetime.datetime):
            first_at = self.first_at.isoformat()
        else:
            first_at = self.first_at

        last = self.last.to_dict()

        last_at: None | str
        if isinstance(self.last_at, datetime.datetime):
            last_at = self.last_at.isoformat()
        else:
            last_at = self.last_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "first": first,
                "first_at": first_at,
                "last": last,
                "last_at": last_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_customer_attribution_first import AdminCustomerAttributionFirst  # noqa: PLC0415
        from ..models.admin_customer_attribution_last import AdminCustomerAttributionLast  # noqa: PLC0415

        d = dict(src_dict)
        first = AdminCustomerAttributionFirst.from_dict(d.pop("first"))

        def _parse_first_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                first_at_type_0 = datetime.datetime.fromisoformat(data)

                return first_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        first_at = _parse_first_at(d.pop("first_at"))

        last = AdminCustomerAttributionLast.from_dict(d.pop("last"))

        def _parse_last_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_at = _parse_last_at(d.pop("last_at"))

        admin_customer_attribution = cls(
            first=first,
            first_at=first_at,
            last=last,
            last_at=last_at,
        )

        admin_customer_attribution.additional_properties = d
        return admin_customer_attribution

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
