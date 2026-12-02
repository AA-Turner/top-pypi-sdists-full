from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.partner_hosting_order_line import PartnerHostingOrderLine
    from ..models.partner_hosting_order_site import PartnerHostingOrderSite
    from ..models.partner_hosting_trial import PartnerHostingTrial


T = TypeVar("T", bound="PartnerHostingOrder")


@_attrs_define
class PartnerHostingOrder:
    """
    Attributes:
        order_id (UUID):
        human_ref (str): The reference the payment page returns to you as `?order=`.
        org_id (UUID):
        trial (None | PartnerHostingTrial): Present on an order placed with `trial: true`; `null` on every other order.
            Until fulfilment starts the trial, `status` is `pending` and the dates are `null`.
        status (str): As on `PartnerOrder`.
        currency (str):
        term_months (int):
        subtotal_minor (int):
        tax_minor (int):
        total_minor (int):
        lines (list[PartnerHostingOrderLine]):
        site (None | PartnerHostingOrderSite):
        subscription_id (None | UUID): The subscription the paid plan line became; `null` until fulfilment.
        pay_url (str | Unset): Only in the response that placed (or replayed) the order: the hosted page the customer
            pays on. It carries a secret that is stored nowhere — treat it as one. Absent on a trial order, which has
            nothing to pay.
        pay_expires_at (datetime.datetime | Unset):
        replaces_subscription_id (None | Unset | UUID): The live plan subscription this order replaces, as named on the
            request (ADR 0036); `null` when the order ADDS a plan. Once fulfilled that subscription is `canceled` and
            `subscription_id` is its replacement.
    """

    order_id: UUID
    human_ref: str
    org_id: UUID
    trial: None | PartnerHostingTrial
    status: str
    currency: str
    term_months: int
    subtotal_minor: int
    tax_minor: int
    total_minor: int
    lines: list[PartnerHostingOrderLine]
    site: None | PartnerHostingOrderSite
    subscription_id: None | UUID
    pay_url: str | Unset = UNSET
    pay_expires_at: datetime.datetime | Unset = UNSET
    replaces_subscription_id: None | Unset | UUID = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.partner_hosting_order_site import PartnerHostingOrderSite  # noqa: PLC0415
        from ..models.partner_hosting_trial import PartnerHostingTrial  # noqa: PLC0415

        order_id = str(self.order_id)

        human_ref = self.human_ref

        org_id = str(self.org_id)

        trial: dict[str, Any] | None
        if isinstance(self.trial, PartnerHostingTrial):
            trial = self.trial.to_dict()
        else:
            trial = self.trial

        status = self.status

        currency = self.currency

        term_months = self.term_months

        subtotal_minor = self.subtotal_minor

        tax_minor = self.tax_minor

        total_minor = self.total_minor

        lines = []
        for lines_item_data in self.lines:
            lines_item = lines_item_data.to_dict()
            lines.append(lines_item)

        site: dict[str, Any] | None
        if isinstance(self.site, PartnerHostingOrderSite):
            site = self.site.to_dict()
        else:
            site = self.site

        subscription_id: None | str
        if isinstance(self.subscription_id, UUID):
            subscription_id = str(self.subscription_id)
        else:
            subscription_id = self.subscription_id

        pay_url = self.pay_url

        pay_expires_at: str | Unset = UNSET
        if not isinstance(self.pay_expires_at, Unset):
            pay_expires_at = self.pay_expires_at.isoformat()

        replaces_subscription_id: None | str | Unset
        if isinstance(self.replaces_subscription_id, Unset):
            replaces_subscription_id = UNSET
        elif isinstance(self.replaces_subscription_id, UUID):
            replaces_subscription_id = str(self.replaces_subscription_id)
        else:
            replaces_subscription_id = self.replaces_subscription_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "order_id": order_id,
                "human_ref": human_ref,
                "org_id": org_id,
                "trial": trial,
                "status": status,
                "currency": currency,
                "term_months": term_months,
                "subtotal_minor": subtotal_minor,
                "tax_minor": tax_minor,
                "total_minor": total_minor,
                "lines": lines,
                "site": site,
                "subscription_id": subscription_id,
            }
        )
        if pay_url is not UNSET:
            field_dict["pay_url"] = pay_url
        if pay_expires_at is not UNSET:
            field_dict["pay_expires_at"] = pay_expires_at
        if replaces_subscription_id is not UNSET:
            field_dict["replaces_subscription_id"] = replaces_subscription_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.partner_hosting_order_line import PartnerHostingOrderLine  # noqa: PLC0415
        from ..models.partner_hosting_order_site import PartnerHostingOrderSite  # noqa: PLC0415
        from ..models.partner_hosting_trial import PartnerHostingTrial  # noqa: PLC0415

        d = dict(src_dict)
        order_id = UUID(d.pop("order_id"))

        human_ref = d.pop("human_ref")

        org_id = UUID(d.pop("org_id"))

        def _parse_trial(data: object) -> None | PartnerHostingTrial:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                trial_type_0 = PartnerHostingTrial.from_dict(data)

                return trial_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | PartnerHostingTrial, data)

        trial = _parse_trial(d.pop("trial"))

        status = d.pop("status")

        currency = d.pop("currency")

        term_months = d.pop("term_months")

        subtotal_minor = d.pop("subtotal_minor")

        tax_minor = d.pop("tax_minor")

        total_minor = d.pop("total_minor")

        lines = []
        _lines = d.pop("lines")
        for lines_item_data in _lines:
            lines_item = PartnerHostingOrderLine.from_dict(lines_item_data)

            lines.append(lines_item)

        def _parse_site(data: object) -> None | PartnerHostingOrderSite:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                site_type_0 = PartnerHostingOrderSite.from_dict(data)

                return site_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | PartnerHostingOrderSite, data)

        site = _parse_site(d.pop("site"))

        def _parse_subscription_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                subscription_id_type_0 = UUID(data)

                return subscription_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        subscription_id = _parse_subscription_id(d.pop("subscription_id"))

        pay_url = d.pop("pay_url", UNSET)

        _pay_expires_at = d.pop("pay_expires_at", UNSET)
        pay_expires_at: datetime.datetime | Unset
        if isinstance(_pay_expires_at, Unset):
            pay_expires_at = UNSET
        else:
            pay_expires_at = datetime.datetime.fromisoformat(_pay_expires_at)

        def _parse_replaces_subscription_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                replaces_subscription_id_type_0 = UUID(data)

                return replaces_subscription_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        replaces_subscription_id = _parse_replaces_subscription_id(d.pop("replaces_subscription_id", UNSET))

        partner_hosting_order = cls(
            order_id=order_id,
            human_ref=human_ref,
            org_id=org_id,
            trial=trial,
            status=status,
            currency=currency,
            term_months=term_months,
            subtotal_minor=subtotal_minor,
            tax_minor=tax_minor,
            total_minor=total_minor,
            lines=lines,
            site=site,
            subscription_id=subscription_id,
            pay_url=pay_url,
            pay_expires_at=pay_expires_at,
            replaces_subscription_id=replaces_subscription_id,
        )

        partner_hosting_order.additional_properties = d
        return partner_hosting_order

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
