from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.extra_fulfilment_type import ExtraFulfilmentType
from ..models.extra_interval import ExtraInterval
from ..models.extra_purchase_failure_class_type_1 import ExtraPurchaseFailureClassType1
from ..models.extra_purchase_failure_class_type_2_type_1 import ExtraPurchaseFailureClassType2Type1
from ..models.extra_purchase_failure_class_type_3_type_1 import ExtraPurchaseFailureClassType3Type1
from ..models.extra_purchase_recurrence import ExtraPurchaseRecurrence
from ..models.extra_purchase_source import ExtraPurchaseSource
from ..models.extra_purchase_status import ExtraPurchaseStatus
from ..models.payment_decline_class import PaymentDeclineClass
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.extra_purchase_arrears import ExtraPurchaseArrears
    from ..models.extra_purchase_renews_as_type_1 import ExtraPurchaseRenewsAsType1
    from ..models.money_amount import MoneyAmount
    from ..models.payment_step import PaymentStep


T = TypeVar("T", bound="PurchaseExtraResponse202")


@_attrs_define
class PurchaseExtraResponse202:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        extra_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        status (ExtraPurchaseStatus): An extra purchase's lifecycle state. `awaiting_payment` (Q225): placed by a one-
            click buy with nothing on file to charge, waiting for the customer to pay its order on-session — never charged,
            never a failure, and not a product the customer holds until it moves to `fulfilling`. `superseded` (Q321): an
            SEO tool tier replaced by an upgrade of the same tool — paid for the periods it covered, its renewal stopped,
            and it no longer grants anything.
        category (str):
        fulfilment_type (ExtraFulfilmentType): How an extra is delivered.
        interval (ExtraInterval): One-off charge or a recurring subscription. `annual` is a PURCHASE term only — an SEO
            tool bought twelve months at a time at V1's yearly saving (D19, 2026-09-25). No catalogue row carries it.
        price (MoneyAmount): A money value — integer minor units + an ISO 4217 code.
        recurrence (ExtraPurchaseRecurrence): Whether the recurrence behind this purchase is still live. `none` = it
            never recurred (a one-off); `active` = a scheduled charge exists; `ended` = it recurred and no longer does.
            Three values rather than a boolean because a one-off and a lapsed subscription are opposite facts that
            `recurring: false` would report identically — only `ended` belongs in an expired section.
        name (str): P2-110: what was bought, in the reader's language (`?locale=`, else the account's stored language).
            Resolved from the add-on whatever its catalogue state, so a withdrawn or staff-only add-on is still named; falls
            back to the name captured at purchase time.
        money_taken (bool | None): P2-110: `true` money was taken for this purchase, `false` none was (a $0 purchase, or
            its order was never paid), `null` this cannot be said (an order refunded since, or a purchase paid from credit).
            A failed purchase's message is chosen from it.
        failure_class (ExtraPurchaseFailureClassType1 | ExtraPurchaseFailureClassType2Type1 |
            ExtraPurchaseFailureClassType3Type1 | None): Why the purchase ended, as a class a client translates (`null` when
            it carries no reason). `failure_reason` is engine prose in English, sometimes a staff note, and is kept for
            support only: show this instead. `other` asserts no cause. `our_side`: it could not be set up on our side; never
            a vendor's name. `cancelled_by_customer`: the customer stopped it themselves (an AI Move they cancelled);
            `cancelled`: it was cancelled some other way.
        payment_class (None | PaymentDeclineClass): For `failure_class: payment_declined`, the refused payment's class
            when the gateway said why, so the screen can use the same sentence as checkout. `null` otherwise.
        created_at (datetime.datetime):
        updated_at (datetime.datetime):
        payment (PaymentStep): The order a one-click purchase was placed as, waiting for an on-session payment (Q225).
            Settle it with `payOrder` (a card, with `gateway`), `openPayPalOrder` + `capturePayPalOrder`, or the crypto
            invoice `payOrder` opens; read its total and tax from `getOrder`. Closing the step without paying may be
            reported with `reportOrderPaymentStepAbandoned`.
        site_id (None | Unset | UUID):
        domain_id (None | Unset | UUID):
        mailbox_id (None | Unset | UUID):
        mail_service_id (None | Unset | UUID):
        source (ExtraPurchaseSource | Unset): Where the sale came from (`zinnhub`, `v1`); empty for our own surfaces.
        order_id (None | Unset | UUID): The order this purchase was charged on — or, while `awaiting_payment` (Q225), is
            waiting to be paid on: settle it with `payOrder`. `null` for a staff comp or a purchase paid from AI credit,
            which have no order.
        next_renewal_on (datetime.date | None | Unset): The next charge date, or `null`. Also `null` for a live charge
            that has no date scheduled yet, so read `recurrence` — not this field — to decide whether a purchase renews at
            all.
        renews_as (ExtraPurchaseRenewsAsType1 | None | Unset): Q321 — the smaller tier of the same SEO tool chosen for
            the next renewal (`scheduleExtraTierSwitch`), or `null` when the purchase renews as itself.
        arrears (ExtraPurchaseArrears | None | Unset): s1014 R40 GAP-5/6/7 (V1 parity). `null`, or this add-on's unpaid
            renewal: `grace` — it keeps working until `freezes_on` (3 days after the renewal fell due); `frozen` — it is
            paused. `amount_owed` is the total of the unpaid renewal `orders` (tax included); paying all of them is paying
            in full, and a paused add-on then comes back automatically within minutes.
        sla_due_at (datetime.datetime | None | Unset):
        completed_at (datetime.datetime | None | Unset):
        comp_ends_at (datetime.datetime | None | Unset): When a staff comp stops granting (`null` = until refunded;
            always `null` for a bought purchase). Once it has passed the add-on is no longer on the customer's plan, so the
            dashboard stops saying it is (r123).
        failure_reason (str | Unset):
    """

    id: UUID
    org_id: UUID
    extra_id: UUID
    status: ExtraPurchaseStatus
    category: str
    fulfilment_type: ExtraFulfilmentType
    interval: ExtraInterval
    price: MoneyAmount
    recurrence: ExtraPurchaseRecurrence
    name: str
    money_taken: bool | None
    failure_class: (
        ExtraPurchaseFailureClassType1
        | ExtraPurchaseFailureClassType2Type1
        | ExtraPurchaseFailureClassType3Type1
        | None
    )
    payment_class: None | PaymentDeclineClass
    created_at: datetime.datetime
    updated_at: datetime.datetime
    payment: PaymentStep
    site_id: None | Unset | UUID = UNSET
    domain_id: None | Unset | UUID = UNSET
    mailbox_id: None | Unset | UUID = UNSET
    mail_service_id: None | Unset | UUID = UNSET
    source: ExtraPurchaseSource | Unset = UNSET
    order_id: None | Unset | UUID = UNSET
    next_renewal_on: datetime.date | None | Unset = UNSET
    renews_as: ExtraPurchaseRenewsAsType1 | None | Unset = UNSET
    arrears: ExtraPurchaseArrears | None | Unset = UNSET
    sla_due_at: datetime.datetime | None | Unset = UNSET
    completed_at: datetime.datetime | None | Unset = UNSET
    comp_ends_at: datetime.datetime | None | Unset = UNSET
    failure_reason: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.extra_purchase_arrears import ExtraPurchaseArrears  # noqa: PLC0415
        from ..models.extra_purchase_renews_as_type_1 import ExtraPurchaseRenewsAsType1  # noqa: PLC0415

        id = str(self.id)

        org_id = str(self.org_id)

        extra_id = str(self.extra_id)

        status = self.status.value

        category = self.category

        fulfilment_type = self.fulfilment_type.value

        interval = self.interval.value

        price = self.price.to_dict()

        recurrence = self.recurrence.value

        name = self.name

        money_taken: bool | None
        money_taken = self.money_taken

        failure_class: None | str
        if isinstance(self.failure_class, ExtraPurchaseFailureClassType1):
            failure_class = self.failure_class.value
        elif isinstance(self.failure_class, ExtraPurchaseFailureClassType2Type1):
            failure_class = self.failure_class.value
        elif isinstance(self.failure_class, ExtraPurchaseFailureClassType3Type1):
            failure_class = self.failure_class.value
        else:
            failure_class = self.failure_class

        payment_class: None | str
        if isinstance(self.payment_class, PaymentDeclineClass):
            payment_class = self.payment_class.value
        else:
            payment_class = self.payment_class

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        payment = self.payment.to_dict()

        site_id: None | str | Unset
        if isinstance(self.site_id, Unset):
            site_id = UNSET
        elif isinstance(self.site_id, UUID):
            site_id = str(self.site_id)
        else:
            site_id = self.site_id

        domain_id: None | str | Unset
        if isinstance(self.domain_id, Unset):
            domain_id = UNSET
        elif isinstance(self.domain_id, UUID):
            domain_id = str(self.domain_id)
        else:
            domain_id = self.domain_id

        mailbox_id: None | str | Unset
        if isinstance(self.mailbox_id, Unset):
            mailbox_id = UNSET
        elif isinstance(self.mailbox_id, UUID):
            mailbox_id = str(self.mailbox_id)
        else:
            mailbox_id = self.mailbox_id

        mail_service_id: None | str | Unset
        if isinstance(self.mail_service_id, Unset):
            mail_service_id = UNSET
        elif isinstance(self.mail_service_id, UUID):
            mail_service_id = str(self.mail_service_id)
        else:
            mail_service_id = self.mail_service_id

        source: str | Unset = UNSET
        if not isinstance(self.source, Unset):
            source = self.source.value

        order_id: None | str | Unset
        if isinstance(self.order_id, Unset):
            order_id = UNSET
        elif isinstance(self.order_id, UUID):
            order_id = str(self.order_id)
        else:
            order_id = self.order_id

        next_renewal_on: None | str | Unset
        if isinstance(self.next_renewal_on, Unset):
            next_renewal_on = UNSET
        elif isinstance(self.next_renewal_on, datetime.date):
            next_renewal_on = self.next_renewal_on.isoformat()
        else:
            next_renewal_on = self.next_renewal_on

        renews_as: dict[str, Any] | None | Unset
        if isinstance(self.renews_as, Unset):
            renews_as = UNSET
        elif isinstance(self.renews_as, ExtraPurchaseRenewsAsType1):
            renews_as = self.renews_as.to_dict()
        else:
            renews_as = self.renews_as

        arrears: dict[str, Any] | None | Unset
        if isinstance(self.arrears, Unset):
            arrears = UNSET
        elif isinstance(self.arrears, ExtraPurchaseArrears):
            arrears = self.arrears.to_dict()
        else:
            arrears = self.arrears

        sla_due_at: None | str | Unset
        if isinstance(self.sla_due_at, Unset):
            sla_due_at = UNSET
        elif isinstance(self.sla_due_at, datetime.datetime):
            sla_due_at = self.sla_due_at.isoformat()
        else:
            sla_due_at = self.sla_due_at

        completed_at: None | str | Unset
        if isinstance(self.completed_at, Unset):
            completed_at = UNSET
        elif isinstance(self.completed_at, datetime.datetime):
            completed_at = self.completed_at.isoformat()
        else:
            completed_at = self.completed_at

        comp_ends_at: None | str | Unset
        if isinstance(self.comp_ends_at, Unset):
            comp_ends_at = UNSET
        elif isinstance(self.comp_ends_at, datetime.datetime):
            comp_ends_at = self.comp_ends_at.isoformat()
        else:
            comp_ends_at = self.comp_ends_at

        failure_reason = self.failure_reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "extra_id": extra_id,
                "status": status,
                "category": category,
                "fulfilment_type": fulfilment_type,
                "interval": interval,
                "price": price,
                "recurrence": recurrence,
                "name": name,
                "money_taken": money_taken,
                "failure_class": failure_class,
                "payment_class": payment_class,
                "created_at": created_at,
                "updated_at": updated_at,
                "payment": payment,
            }
        )
        if site_id is not UNSET:
            field_dict["site_id"] = site_id
        if domain_id is not UNSET:
            field_dict["domain_id"] = domain_id
        if mailbox_id is not UNSET:
            field_dict["mailbox_id"] = mailbox_id
        if mail_service_id is not UNSET:
            field_dict["mail_service_id"] = mail_service_id
        if source is not UNSET:
            field_dict["source"] = source
        if order_id is not UNSET:
            field_dict["order_id"] = order_id
        if next_renewal_on is not UNSET:
            field_dict["next_renewal_on"] = next_renewal_on
        if renews_as is not UNSET:
            field_dict["renews_as"] = renews_as
        if arrears is not UNSET:
            field_dict["arrears"] = arrears
        if sla_due_at is not UNSET:
            field_dict["sla_due_at"] = sla_due_at
        if completed_at is not UNSET:
            field_dict["completed_at"] = completed_at
        if comp_ends_at is not UNSET:
            field_dict["comp_ends_at"] = comp_ends_at
        if failure_reason is not UNSET:
            field_dict["failure_reason"] = failure_reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.extra_purchase_arrears import ExtraPurchaseArrears  # noqa: PLC0415
        from ..models.extra_purchase_renews_as_type_1 import ExtraPurchaseRenewsAsType1  # noqa: PLC0415
        from ..models.money_amount import MoneyAmount  # noqa: PLC0415
        from ..models.payment_step import PaymentStep  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        extra_id = UUID(d.pop("extra_id"))

        status = ExtraPurchaseStatus(d.pop("status"))

        category = d.pop("category")

        fulfilment_type = ExtraFulfilmentType(d.pop("fulfilment_type"))

        interval = ExtraInterval(d.pop("interval"))

        price = MoneyAmount.from_dict(d.pop("price"))

        recurrence = ExtraPurchaseRecurrence(d.pop("recurrence"))

        name = d.pop("name")

        def _parse_money_taken(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        money_taken = _parse_money_taken(d.pop("money_taken"))

        def _parse_failure_class(
            data: object,
        ) -> (
            ExtraPurchaseFailureClassType1
            | ExtraPurchaseFailureClassType2Type1
            | ExtraPurchaseFailureClassType3Type1
            | None
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                failure_class_type_1 = ExtraPurchaseFailureClassType1(data)

                return failure_class_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                failure_class_type_2_type_1 = ExtraPurchaseFailureClassType2Type1(data)

                return failure_class_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                failure_class_type_3_type_1 = ExtraPurchaseFailureClassType3Type1(data)

                return failure_class_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                ExtraPurchaseFailureClassType1
                | ExtraPurchaseFailureClassType2Type1
                | ExtraPurchaseFailureClassType3Type1
                | None,
                data,
            )

        failure_class = _parse_failure_class(d.pop("failure_class"))

        def _parse_payment_class(data: object) -> None | PaymentDeclineClass:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                payment_class_type_0 = PaymentDeclineClass(data)

                return payment_class_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | PaymentDeclineClass, data)

        payment_class = _parse_payment_class(d.pop("payment_class"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        payment = PaymentStep.from_dict(d.pop("payment"))

        def _parse_site_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                site_id_type_0 = UUID(data)

                return site_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        site_id = _parse_site_id(d.pop("site_id", UNSET))

        def _parse_domain_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                domain_id_type_0 = UUID(data)

                return domain_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        domain_id = _parse_domain_id(d.pop("domain_id", UNSET))

        def _parse_mailbox_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                mailbox_id_type_0 = UUID(data)

                return mailbox_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        mailbox_id = _parse_mailbox_id(d.pop("mailbox_id", UNSET))

        def _parse_mail_service_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                mail_service_id_type_0 = UUID(data)

                return mail_service_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        mail_service_id = _parse_mail_service_id(d.pop("mail_service_id", UNSET))

        _source = d.pop("source", UNSET)
        source: ExtraPurchaseSource | Unset
        if isinstance(_source, Unset):
            source = UNSET
        else:
            source = ExtraPurchaseSource(_source)

        def _parse_order_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                order_id_type_0 = UUID(data)

                return order_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        order_id = _parse_order_id(d.pop("order_id", UNSET))

        def _parse_next_renewal_on(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                next_renewal_on_type_0 = datetime.date.fromisoformat(data)

                return next_renewal_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        next_renewal_on = _parse_next_renewal_on(d.pop("next_renewal_on", UNSET))

        def _parse_renews_as(data: object) -> ExtraPurchaseRenewsAsType1 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                renews_as_type_1 = ExtraPurchaseRenewsAsType1.from_dict(data)

                return renews_as_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ExtraPurchaseRenewsAsType1 | None | Unset, data)

        renews_as = _parse_renews_as(d.pop("renews_as", UNSET))

        def _parse_arrears(data: object) -> ExtraPurchaseArrears | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                arrears_type_1 = ExtraPurchaseArrears.from_dict(data)

                return arrears_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ExtraPurchaseArrears | None | Unset, data)

        arrears = _parse_arrears(d.pop("arrears", UNSET))

        def _parse_sla_due_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                sla_due_at_type_0 = datetime.datetime.fromisoformat(data)

                return sla_due_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        sla_due_at = _parse_sla_due_at(d.pop("sla_due_at", UNSET))

        def _parse_completed_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                completed_at_type_0 = datetime.datetime.fromisoformat(data)

                return completed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        completed_at = _parse_completed_at(d.pop("completed_at", UNSET))

        def _parse_comp_ends_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                comp_ends_at_type_0 = datetime.datetime.fromisoformat(data)

                return comp_ends_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        comp_ends_at = _parse_comp_ends_at(d.pop("comp_ends_at", UNSET))

        failure_reason = d.pop("failure_reason", UNSET)

        purchase_extra_response_202 = cls(
            id=id,
            org_id=org_id,
            extra_id=extra_id,
            status=status,
            category=category,
            fulfilment_type=fulfilment_type,
            interval=interval,
            price=price,
            recurrence=recurrence,
            name=name,
            money_taken=money_taken,
            failure_class=failure_class,
            payment_class=payment_class,
            created_at=created_at,
            updated_at=updated_at,
            payment=payment,
            site_id=site_id,
            domain_id=domain_id,
            mailbox_id=mailbox_id,
            mail_service_id=mail_service_id,
            source=source,
            order_id=order_id,
            next_renewal_on=next_renewal_on,
            renews_as=renews_as,
            arrears=arrears,
            sla_due_at=sla_due_at,
            completed_at=completed_at,
            comp_ends_at=comp_ends_at,
            failure_reason=failure_reason,
        )

        purchase_extra_response_202.additional_properties = d
        return purchase_extra_response_202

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
