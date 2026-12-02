from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplacePayoutStatementLinesItem")


@_attrs_define
class MarketplacePayoutStatementLinesItem:
    """
    Attributes:
        sale_id (None | str | Unset):
        order_date (datetime.date | None | Unset):
        accepted_at (datetime.datetime | None | Unset):
        description (str | Unset):
        gross_minor (int | Unset):
        commission_minor (int | Unset):
        net_minor (int | Unset):
    """

    sale_id: None | str | Unset = UNSET
    order_date: datetime.date | None | Unset = UNSET
    accepted_at: datetime.datetime | None | Unset = UNSET
    description: str | Unset = UNSET
    gross_minor: int | Unset = UNSET
    commission_minor: int | Unset = UNSET
    net_minor: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        sale_id: None | str | Unset
        if isinstance(self.sale_id, Unset):
            sale_id = UNSET
        else:
            sale_id = self.sale_id

        order_date: None | str | Unset
        if isinstance(self.order_date, Unset):
            order_date = UNSET
        elif isinstance(self.order_date, datetime.date):
            order_date = self.order_date.isoformat()
        else:
            order_date = self.order_date

        accepted_at: None | str | Unset
        if isinstance(self.accepted_at, Unset):
            accepted_at = UNSET
        elif isinstance(self.accepted_at, datetime.datetime):
            accepted_at = self.accepted_at.isoformat()
        else:
            accepted_at = self.accepted_at

        description = self.description

        gross_minor = self.gross_minor

        commission_minor = self.commission_minor

        net_minor = self.net_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if sale_id is not UNSET:
            field_dict["sale_id"] = sale_id
        if order_date is not UNSET:
            field_dict["order_date"] = order_date
        if accepted_at is not UNSET:
            field_dict["accepted_at"] = accepted_at
        if description is not UNSET:
            field_dict["description"] = description
        if gross_minor is not UNSET:
            field_dict["gross_minor"] = gross_minor
        if commission_minor is not UNSET:
            field_dict["commission_minor"] = commission_minor
        if net_minor is not UNSET:
            field_dict["net_minor"] = net_minor

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_sale_id(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        sale_id = _parse_sale_id(d.pop("sale_id", UNSET))

        def _parse_order_date(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                order_date_type_0 = datetime.date.fromisoformat(data)

                return order_date_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        order_date = _parse_order_date(d.pop("order_date", UNSET))

        def _parse_accepted_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                accepted_at_type_0 = datetime.datetime.fromisoformat(data)

                return accepted_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        accepted_at = _parse_accepted_at(d.pop("accepted_at", UNSET))

        description = d.pop("description", UNSET)

        gross_minor = d.pop("gross_minor", UNSET)

        commission_minor = d.pop("commission_minor", UNSET)

        net_minor = d.pop("net_minor", UNSET)

        marketplace_payout_statement_lines_item = cls(
            sale_id=sale_id,
            order_date=order_date,
            accepted_at=accepted_at,
            description=description,
            gross_minor=gross_minor,
            commission_minor=commission_minor,
            net_minor=net_minor,
        )

        marketplace_payout_statement_lines_item.additional_properties = d
        return marketplace_payout_statement_lines_item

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
