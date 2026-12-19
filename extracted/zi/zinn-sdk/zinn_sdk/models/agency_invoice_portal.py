from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.agency_invoice_portal_direction import AgencyInvoicePortalDirection
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.agency_invoice_portal_buyer import AgencyInvoicePortalBuyer
    from ..models.agency_invoice_portal_labels import AgencyInvoicePortalLabels
    from ..models.agency_invoice_portal_lines_item import AgencyInvoicePortalLinesItem
    from ..models.agency_invoice_portal_offline import AgencyInvoicePortalOffline
    from ..models.agency_invoice_portal_seller import AgencyInvoicePortalSeller
    from ..models.agency_invoice_portal_tax_groups_item import AgencyInvoicePortalTaxGroupsItem


T = TypeVar("T", bound="AgencyInvoicePortal")


@_attrs_define
class AgencyInvoicePortal:
    """The invoice as the payer sees it — already localized and already formatted, so the page needs no money or date logic
    of its own.

        Attributes:
            number (str):
            status (str):
            currency (str):
            total (str):
            amount_due_minor (int):
            issue_date (datetime.date | Unset):
            due_date (datetime.date | None | Unset):
            seller (AgencyInvoicePortalSeller | Unset): The issuing agency, frozen at issue.
            buyer (AgencyInvoicePortalBuyer | Unset):
            lines (list[AgencyInvoicePortalLinesItem] | Unset):
            tax_groups (list[AgencyInvoicePortalTaxGroupsItem] | Unset):
            subtotal (str | Unset):
            tax_total (str | Unset):
            amount_due (str | Unset):
            labels (AgencyInvoicePortalLabels | Unset): Every label on the page, already in the client's language. ⛔ Served
                from the platform's translation catalogue rather than a gettext call: this engine has no `.po` files, so
                `gettext` would return English for ever in all 58 locales with nothing red anywhere.
            direction (AgencyInvoicePortalDirection | Unset):
            notes (str | Unset):
            offline (AgencyInvoicePortalOffline | Unset): How to pay when the agency has connected no gateway — their own
                written payment instructions and contact address, frozen onto the document. ⭐ A payment page that offered
                nothing to such an agency's client would be useless to them.
            can_pay_online (bool | Unset): Whether the page offers a Pay button. `false` when the agency has no gateway, or
                a Stripe gateway with no publishable key (no card could be taken); the offline payment details still show.
    """

    number: str
    status: str
    currency: str
    total: str
    amount_due_minor: int
    issue_date: datetime.date | Unset = UNSET
    due_date: datetime.date | None | Unset = UNSET
    seller: AgencyInvoicePortalSeller | Unset = UNSET
    buyer: AgencyInvoicePortalBuyer | Unset = UNSET
    lines: list[AgencyInvoicePortalLinesItem] | Unset = UNSET
    tax_groups: list[AgencyInvoicePortalTaxGroupsItem] | Unset = UNSET
    subtotal: str | Unset = UNSET
    tax_total: str | Unset = UNSET
    amount_due: str | Unset = UNSET
    labels: AgencyInvoicePortalLabels | Unset = UNSET
    direction: AgencyInvoicePortalDirection | Unset = UNSET
    notes: str | Unset = UNSET
    offline: AgencyInvoicePortalOffline | Unset = UNSET
    can_pay_online: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        number = self.number

        status = self.status

        currency = self.currency

        total = self.total

        amount_due_minor = self.amount_due_minor

        issue_date: str | Unset = UNSET
        if not isinstance(self.issue_date, Unset):
            issue_date = self.issue_date.isoformat()

        due_date: None | str | Unset
        if isinstance(self.due_date, Unset):
            due_date = UNSET
        elif isinstance(self.due_date, datetime.date):
            due_date = self.due_date.isoformat()
        else:
            due_date = self.due_date

        seller: dict[str, Any] | Unset = UNSET
        if not isinstance(self.seller, Unset):
            seller = self.seller.to_dict()

        buyer: dict[str, Any] | Unset = UNSET
        if not isinstance(self.buyer, Unset):
            buyer = self.buyer.to_dict()

        lines: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.lines, Unset):
            lines = []
            for lines_item_data in self.lines:
                lines_item = lines_item_data.to_dict()
                lines.append(lines_item)

        tax_groups: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.tax_groups, Unset):
            tax_groups = []
            for tax_groups_item_data in self.tax_groups:
                tax_groups_item = tax_groups_item_data.to_dict()
                tax_groups.append(tax_groups_item)

        subtotal = self.subtotal

        tax_total = self.tax_total

        amount_due = self.amount_due

        labels: dict[str, Any] | Unset = UNSET
        if not isinstance(self.labels, Unset):
            labels = self.labels.to_dict()

        direction: str | Unset = UNSET
        if not isinstance(self.direction, Unset):
            direction = self.direction.value

        notes = self.notes

        offline: dict[str, Any] | Unset = UNSET
        if not isinstance(self.offline, Unset):
            offline = self.offline.to_dict()

        can_pay_online = self.can_pay_online

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "number": number,
                "status": status,
                "currency": currency,
                "total": total,
                "amount_due_minor": amount_due_minor,
            }
        )
        if issue_date is not UNSET:
            field_dict["issue_date"] = issue_date
        if due_date is not UNSET:
            field_dict["due_date"] = due_date
        if seller is not UNSET:
            field_dict["seller"] = seller
        if buyer is not UNSET:
            field_dict["buyer"] = buyer
        if lines is not UNSET:
            field_dict["lines"] = lines
        if tax_groups is not UNSET:
            field_dict["tax_groups"] = tax_groups
        if subtotal is not UNSET:
            field_dict["subtotal"] = subtotal
        if tax_total is not UNSET:
            field_dict["tax_total"] = tax_total
        if amount_due is not UNSET:
            field_dict["amount_due"] = amount_due
        if labels is not UNSET:
            field_dict["labels"] = labels
        if direction is not UNSET:
            field_dict["direction"] = direction
        if notes is not UNSET:
            field_dict["notes"] = notes
        if offline is not UNSET:
            field_dict["offline"] = offline
        if can_pay_online is not UNSET:
            field_dict["can_pay_online"] = can_pay_online

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.agency_invoice_portal_buyer import AgencyInvoicePortalBuyer  # noqa: PLC0415
        from ..models.agency_invoice_portal_labels import AgencyInvoicePortalLabels  # noqa: PLC0415
        from ..models.agency_invoice_portal_lines_item import AgencyInvoicePortalLinesItem  # noqa: PLC0415
        from ..models.agency_invoice_portal_offline import AgencyInvoicePortalOffline  # noqa: PLC0415
        from ..models.agency_invoice_portal_seller import AgencyInvoicePortalSeller  # noqa: PLC0415
        from ..models.agency_invoice_portal_tax_groups_item import AgencyInvoicePortalTaxGroupsItem  # noqa: PLC0415

        d = dict(src_dict)
        number = d.pop("number")

        status = d.pop("status")

        currency = d.pop("currency")

        total = d.pop("total")

        amount_due_minor = d.pop("amount_due_minor")

        _issue_date = d.pop("issue_date", UNSET)
        issue_date: datetime.date | Unset
        if isinstance(_issue_date, Unset):
            issue_date = UNSET
        else:
            issue_date = datetime.date.fromisoformat(_issue_date)

        def _parse_due_date(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                due_date_type_0 = datetime.date.fromisoformat(data)

                return due_date_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        due_date = _parse_due_date(d.pop("due_date", UNSET))

        _seller = d.pop("seller", UNSET)
        seller: AgencyInvoicePortalSeller | Unset
        if isinstance(_seller, Unset):
            seller = UNSET
        else:
            seller = AgencyInvoicePortalSeller.from_dict(_seller)

        _buyer = d.pop("buyer", UNSET)
        buyer: AgencyInvoicePortalBuyer | Unset
        if isinstance(_buyer, Unset):
            buyer = UNSET
        else:
            buyer = AgencyInvoicePortalBuyer.from_dict(_buyer)

        _lines = d.pop("lines", UNSET)
        lines: list[AgencyInvoicePortalLinesItem] | Unset = UNSET
        if _lines is not UNSET:
            lines = []
            for lines_item_data in _lines:
                lines_item = AgencyInvoicePortalLinesItem.from_dict(lines_item_data)

                lines.append(lines_item)

        _tax_groups = d.pop("tax_groups", UNSET)
        tax_groups: list[AgencyInvoicePortalTaxGroupsItem] | Unset = UNSET
        if _tax_groups is not UNSET:
            tax_groups = []
            for tax_groups_item_data in _tax_groups:
                tax_groups_item = AgencyInvoicePortalTaxGroupsItem.from_dict(tax_groups_item_data)

                tax_groups.append(tax_groups_item)

        subtotal = d.pop("subtotal", UNSET)

        tax_total = d.pop("tax_total", UNSET)

        amount_due = d.pop("amount_due", UNSET)

        _labels = d.pop("labels", UNSET)
        labels: AgencyInvoicePortalLabels | Unset
        if isinstance(_labels, Unset):
            labels = UNSET
        else:
            labels = AgencyInvoicePortalLabels.from_dict(_labels)

        _direction = d.pop("direction", UNSET)
        direction: AgencyInvoicePortalDirection | Unset
        if isinstance(_direction, Unset):
            direction = UNSET
        else:
            direction = AgencyInvoicePortalDirection(_direction)

        notes = d.pop("notes", UNSET)

        _offline = d.pop("offline", UNSET)
        offline: AgencyInvoicePortalOffline | Unset
        if isinstance(_offline, Unset):
            offline = UNSET
        else:
            offline = AgencyInvoicePortalOffline.from_dict(_offline)

        can_pay_online = d.pop("can_pay_online", UNSET)

        agency_invoice_portal = cls(
            number=number,
            status=status,
            currency=currency,
            total=total,
            amount_due_minor=amount_due_minor,
            issue_date=issue_date,
            due_date=due_date,
            seller=seller,
            buyer=buyer,
            lines=lines,
            tax_groups=tax_groups,
            subtotal=subtotal,
            tax_total=tax_total,
            amount_due=amount_due,
            labels=labels,
            direction=direction,
            notes=notes,
            offline=offline,
            can_pay_online=can_pay_online,
        )

        agency_invoice_portal.additional_properties = d
        return agency_invoice_portal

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
