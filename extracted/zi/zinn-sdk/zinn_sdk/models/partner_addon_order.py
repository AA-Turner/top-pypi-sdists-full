from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.partner_addon_order_line import PartnerAddonOrderLine


T = TypeVar("T", bound="PartnerAddonOrder")


@_attrs_define
class PartnerAddonOrder:
    """
    Attributes:
        order_id (UUID):
        human_ref (str): The reference the payment page returns to you as `?order=`.
        org_id (UUID):
        status (str): As on `PartnerOrder`.
        currency (str):
        site_id (None | UUID): The site the add-ons are for.
        subtotal_minor (int):
        tax_minor (int):
        total_minor (int):
        lines (list[PartnerAddonOrderLine]):
        pay_url (str | Unset): Only in the response that placed (or replayed) the order: the hosted page the customer
            pays on. It carries a secret that is stored nowhere — treat it as one.
        pay_expires_at (datetime.datetime | Unset):
    """

    order_id: UUID
    human_ref: str
    org_id: UUID
    status: str
    currency: str
    site_id: None | UUID
    subtotal_minor: int
    tax_minor: int
    total_minor: int
    lines: list[PartnerAddonOrderLine]
    pay_url: str | Unset = UNSET
    pay_expires_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        order_id = str(self.order_id)

        human_ref = self.human_ref

        org_id = str(self.org_id)

        status = self.status

        currency = self.currency

        site_id: None | str
        if isinstance(self.site_id, UUID):
            site_id = str(self.site_id)
        else:
            site_id = self.site_id

        subtotal_minor = self.subtotal_minor

        tax_minor = self.tax_minor

        total_minor = self.total_minor

        lines = []
        for lines_item_data in self.lines:
            lines_item = lines_item_data.to_dict()
            lines.append(lines_item)

        pay_url = self.pay_url

        pay_expires_at: str | Unset = UNSET
        if not isinstance(self.pay_expires_at, Unset):
            pay_expires_at = self.pay_expires_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "order_id": order_id,
                "human_ref": human_ref,
                "org_id": org_id,
                "status": status,
                "currency": currency,
                "site_id": site_id,
                "subtotal_minor": subtotal_minor,
                "tax_minor": tax_minor,
                "total_minor": total_minor,
                "lines": lines,
            }
        )
        if pay_url is not UNSET:
            field_dict["pay_url"] = pay_url
        if pay_expires_at is not UNSET:
            field_dict["pay_expires_at"] = pay_expires_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.partner_addon_order_line import PartnerAddonOrderLine  # noqa: PLC0415

        d = dict(src_dict)
        order_id = UUID(d.pop("order_id"))

        human_ref = d.pop("human_ref")

        org_id = UUID(d.pop("org_id"))

        status = d.pop("status")

        currency = d.pop("currency")

        def _parse_site_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                site_id_type_0 = UUID(data)

                return site_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        site_id = _parse_site_id(d.pop("site_id"))

        subtotal_minor = d.pop("subtotal_minor")

        tax_minor = d.pop("tax_minor")

        total_minor = d.pop("total_minor")

        lines = []
        _lines = d.pop("lines")
        for lines_item_data in _lines:
            lines_item = PartnerAddonOrderLine.from_dict(lines_item_data)

            lines.append(lines_item)

        pay_url = d.pop("pay_url", UNSET)

        _pay_expires_at = d.pop("pay_expires_at", UNSET)
        pay_expires_at: datetime.datetime | Unset
        if isinstance(_pay_expires_at, Unset):
            pay_expires_at = UNSET
        else:
            pay_expires_at = datetime.datetime.fromisoformat(_pay_expires_at)

        partner_addon_order = cls(
            order_id=order_id,
            human_ref=human_ref,
            org_id=org_id,
            status=status,
            currency=currency,
            site_id=site_id,
            subtotal_minor=subtotal_minor,
            tax_minor=tax_minor,
            total_minor=total_minor,
            lines=lines,
            pay_url=pay_url,
            pay_expires_at=pay_expires_at,
        )

        partner_addon_order.additional_properties = d
        return partner_addon_order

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
