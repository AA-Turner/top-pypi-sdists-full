from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.renewal_method_method_type_1 import RenewalMethodMethodType1
from ..models.renewal_method_method_type_2_type_1 import RenewalMethodMethodType2Type1
from ..models.renewal_method_method_type_3_type_1 import RenewalMethodMethodType3Type1
from ..models.renewal_method_mode import RenewalMethodMode
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.renewal_charged_to import RenewalChargedTo


T = TypeVar("T", bound="RenewalMethod")


@_attrs_define
class RenewalMethod:
    """
    Attributes:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        mode (RenewalMethodMode):
        method (None | RenewalMethodMethodType1 | RenewalMethodMethodType2Type1 | RenewalMethodMethodType3Type1): The
            automatic method (`card`, `paypal`); `crypto` while the plan renews by hand with a crypto payment link on each
            renewal invoice; null when by hand otherwise.
        paypal_agreement_active (bool): True when a PayPal agreement is bound to this plan.
        paid_until (datetime.datetime): The end of the paid period. No change of method moves it.
        approval_url (None | str): Where the buyer approves a new PayPal agreement; null otherwise.
        paypal_offered (bool | Unset): Whether PayPal may be chosen as this plan's automatic method. False where the
            account's market row withholds PayPal renewals (DAY-0039); choosing it then answers `422` `PAYPAL_NOT_OFFERED`.
            Always true while the plan already renews by PayPal.
        payment_method_id (None | Unset | UUID): DAY-0031: the saved card the customer chose to pay THIS plan; null =
            the account's primary card (every plan until one is chosen). Only set while `method` is `card`. The renewal
            charges this card first while it is active and chargeable, else the primary.
        charged_to (None | RenewalChargedTo | Unset): What the automatic renewal is charged to (display only, never a
            full card number): the chosen card's (`payment_method_id`) or else the primary card's brand, last four and
            expiry; the PayPal agreement reference; or the masked address the renewal invoice with its crypto link is
            e-mailed to. Null when the plan renews by hand without crypto or no card is saved.
    """

    subscription_id: UUID
    mode: RenewalMethodMode
    method: None | RenewalMethodMethodType1 | RenewalMethodMethodType2Type1 | RenewalMethodMethodType3Type1
    paypal_agreement_active: bool
    paid_until: datetime.datetime
    approval_url: None | str
    paypal_offered: bool | Unset = UNSET
    payment_method_id: None | Unset | UUID = UNSET
    charged_to: None | RenewalChargedTo | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.renewal_charged_to import RenewalChargedTo  # noqa: PLC0415

        subscription_id = str(self.subscription_id)

        mode = self.mode.value

        method: None | str
        if isinstance(self.method, RenewalMethodMethodType1):
            method = self.method.value
        elif isinstance(self.method, RenewalMethodMethodType2Type1):
            method = self.method.value
        elif isinstance(self.method, RenewalMethodMethodType3Type1):
            method = self.method.value
        else:
            method = self.method

        paypal_agreement_active = self.paypal_agreement_active

        paid_until = self.paid_until.isoformat()

        approval_url: None | str
        approval_url = self.approval_url

        paypal_offered = self.paypal_offered

        payment_method_id: None | str | Unset
        if isinstance(self.payment_method_id, Unset):
            payment_method_id = UNSET
        elif isinstance(self.payment_method_id, UUID):
            payment_method_id = str(self.payment_method_id)
        else:
            payment_method_id = self.payment_method_id

        charged_to: dict[str, Any] | None | Unset
        if isinstance(self.charged_to, Unset):
            charged_to = UNSET
        elif isinstance(self.charged_to, RenewalChargedTo):
            charged_to = self.charged_to.to_dict()
        else:
            charged_to = self.charged_to

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "subscription_id": subscription_id,
                "mode": mode,
                "method": method,
                "paypal_agreement_active": paypal_agreement_active,
                "paid_until": paid_until,
                "approval_url": approval_url,
            }
        )
        if paypal_offered is not UNSET:
            field_dict["paypal_offered"] = paypal_offered
        if payment_method_id is not UNSET:
            field_dict["payment_method_id"] = payment_method_id
        if charged_to is not UNSET:
            field_dict["charged_to"] = charged_to

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.renewal_charged_to import RenewalChargedTo  # noqa: PLC0415

        d = dict(src_dict)
        subscription_id = UUID(d.pop("subscription_id"))

        mode = RenewalMethodMode(d.pop("mode"))

        def _parse_method(
            data: object,
        ) -> None | RenewalMethodMethodType1 | RenewalMethodMethodType2Type1 | RenewalMethodMethodType3Type1:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                method_type_1 = RenewalMethodMethodType1(data)

                return method_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                method_type_2_type_1 = RenewalMethodMethodType2Type1(data)

                return method_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                method_type_3_type_1 = RenewalMethodMethodType3Type1(data)

                return method_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                None | RenewalMethodMethodType1 | RenewalMethodMethodType2Type1 | RenewalMethodMethodType3Type1, data
            )

        method = _parse_method(d.pop("method"))

        paypal_agreement_active = d.pop("paypal_agreement_active")

        paid_until = datetime.datetime.fromisoformat(d.pop("paid_until"))

        def _parse_approval_url(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        approval_url = _parse_approval_url(d.pop("approval_url"))

        paypal_offered = d.pop("paypal_offered", UNSET)

        def _parse_payment_method_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                payment_method_id_type_0 = UUID(data)

                return payment_method_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        payment_method_id = _parse_payment_method_id(d.pop("payment_method_id", UNSET))

        def _parse_charged_to(data: object) -> None | RenewalChargedTo | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                charged_to_type_0 = RenewalChargedTo.from_dict(data)

                return charged_to_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | RenewalChargedTo | Unset, data)

        charged_to = _parse_charged_to(d.pop("charged_to", UNSET))

        renewal_method = cls(
            subscription_id=subscription_id,
            mode=mode,
            method=method,
            paypal_agreement_active=paypal_agreement_active,
            paid_until=paid_until,
            approval_url=approval_url,
            paypal_offered=paypal_offered,
            payment_method_id=payment_method_id,
            charged_to=charged_to,
        )

        renewal_method.additional_properties = d
        return renewal_method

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
