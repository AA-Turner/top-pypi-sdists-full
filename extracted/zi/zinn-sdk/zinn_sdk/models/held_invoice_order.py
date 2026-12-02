from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.held_invoice_order_state import HeldInvoiceOrderState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.held_invoice_resolution import HeldInvoiceResolution


T = TypeVar("T", bound="HeldInvoiceOrder")


@_attrs_define
class HeldInvoiceOrder:
    """
    Attributes:
        order_id (UUID):
        human_ref (str):
        org_id (UUID):
        org_name (str):
        org_internal (bool): The org carries the accounting exclusion flag.
        customer_email (str):
        supply_date (datetime.date):
        currency (str):
        total_minor (int): The gross paid
        billing_country (str):
        state (HeldInvoiceOrderState):
        resolution (HeldInvoiceResolution | None | Unset):
    """

    order_id: UUID
    human_ref: str
    org_id: UUID
    org_name: str
    org_internal: bool
    customer_email: str
    supply_date: datetime.date
    currency: str
    total_minor: int
    billing_country: str
    state: HeldInvoiceOrderState
    resolution: HeldInvoiceResolution | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.held_invoice_resolution import HeldInvoiceResolution  # noqa: PLC0415

        order_id = str(self.order_id)

        human_ref = self.human_ref

        org_id = str(self.org_id)

        org_name = self.org_name

        org_internal = self.org_internal

        customer_email = self.customer_email

        supply_date = self.supply_date.isoformat()

        currency = self.currency

        total_minor = self.total_minor

        billing_country = self.billing_country

        state = self.state.value

        resolution: dict[str, Any] | None | Unset
        if isinstance(self.resolution, Unset):
            resolution = UNSET
        elif isinstance(self.resolution, HeldInvoiceResolution):
            resolution = self.resolution.to_dict()
        else:
            resolution = self.resolution

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "order_id": order_id,
                "human_ref": human_ref,
                "org_id": org_id,
                "org_name": org_name,
                "org_internal": org_internal,
                "customer_email": customer_email,
                "supply_date": supply_date,
                "currency": currency,
                "total_minor": total_minor,
                "billing_country": billing_country,
                "state": state,
            }
        )
        if resolution is not UNSET:
            field_dict["resolution"] = resolution

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.held_invoice_resolution import HeldInvoiceResolution  # noqa: PLC0415

        d = dict(src_dict)
        order_id = UUID(d.pop("order_id"))

        human_ref = d.pop("human_ref")

        org_id = UUID(d.pop("org_id"))

        org_name = d.pop("org_name")

        org_internal = d.pop("org_internal")

        customer_email = d.pop("customer_email")

        supply_date = datetime.date.fromisoformat(d.pop("supply_date"))

        currency = d.pop("currency")

        total_minor = d.pop("total_minor")

        billing_country = d.pop("billing_country")

        state = HeldInvoiceOrderState(d.pop("state"))

        def _parse_resolution(data: object) -> HeldInvoiceResolution | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                resolution_type_1 = HeldInvoiceResolution.from_dict(data)

                return resolution_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(HeldInvoiceResolution | None | Unset, data)

        resolution = _parse_resolution(d.pop("resolution", UNSET))

        held_invoice_order = cls(
            order_id=order_id,
            human_ref=human_ref,
            org_id=org_id,
            org_name=org_name,
            org_internal=org_internal,
            customer_email=customer_email,
            supply_date=supply_date,
            currency=currency,
            total_minor=total_minor,
            billing_country=billing_country,
            state=state,
            resolution=resolution,
        )

        held_invoice_order.additional_properties = d
        return held_invoice_order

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
