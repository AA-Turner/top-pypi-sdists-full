from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.payment_form_failure_gateway import PaymentFormFailureGateway
from ..models.payment_form_failure_stage import PaymentFormFailureStage
from ..types import UNSET, Unset

T = TypeVar("T", bound="PaymentFormFailure")


@_attrs_define
class PaymentFormFailure:
    """What broke in the customer's browser on the add-a-payment-method form. `reason` is the SDK's own short message (for
    example `Failed to load Stripe.js`), never card data.

        Attributes:
            gateway (PaymentFormFailureGateway): Which payment form failed.
            stage (PaymentFormFailureStage): `load` — the vendor's script did not load (blocked, offline, CSP); `mount` —
                the script loaded but the form did not render; `confirm` — saving broke for a reason that is not the customer's
                (a network or gateway error, never a decline or an incomplete field).
            org_id (UUID | Unset): Organization the form was adding a method to. Defaults to the caller's own; the caller
                must hold `billing.payment.manage` there.
            reason (str | Unset): The SDK's own message, trimmed. Optional.
    """

    gateway: PaymentFormFailureGateway
    stage: PaymentFormFailureStage
    org_id: UUID | Unset = UNSET
    reason: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        gateway = self.gateway.value

        stage = self.stage.value

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        reason = self.reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "gateway": gateway,
                "stage": stage,
            }
        )
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if reason is not UNSET:
            field_dict["reason"] = reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        gateway = PaymentFormFailureGateway(d.pop("gateway"))

        stage = PaymentFormFailureStage(d.pop("stage"))

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        reason = d.pop("reason", UNSET)

        payment_form_failure = cls(
            gateway=gateway,
            stage=stage,
            org_id=org_id,
            reason=reason,
        )

        payment_form_failure.additional_properties = d
        return payment_form_failure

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
