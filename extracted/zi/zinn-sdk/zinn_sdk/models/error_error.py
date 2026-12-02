from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.connection_dependants import ConnectionDependants
    from ..models.credits_offer import CreditsOffer
    from ..models.error_detail import ErrorDetail
    from ..models.payment_step import PaymentStep
    from ..models.refusal import Refusal
    from ..models.vendor_failure import VendorFailure


T = TypeVar("T", bound="ErrorError")


@_attrs_define
class ErrorError:
    """
    Attributes:
        code (str): Stable machine-readable error code (SCREAMING_SNAKE_CASE). Example: NOT_FOUND.
        message (str): Human-readable summary, in ENGLISH. ⛔⛔ This said "localizable" for a year and nothing localized
            it: every refusal on the estate was composed in English at the point it was raised, and 255 of them reached a
            reader as a sentence (W43-138). The localized half is `refusal` below — this field is the fallback and the
            SDK/CLI answer, not a translated string. Example: The requested organization does not exist or is not in scope..
        request_id (str): Correlation ID; quote it in support requests. Example: req_0190f1a23b4c.
        details (list[ErrorDetail] | Unset): Field-level validation problems, when applicable.
        failure (VendorFailure | Unset): One vendor failure, in the shape every AI surface renders. ⚖️ `CLAUDE.md` §57,
            owner ruling 2026-09-03: when an AI call fails, tell the customer whether the **provider** is down or whether
            **their own** account with that provider needs attention, and link that provider's own status board in a new
            tab.

            ⛔⛔ The vendor is named only when the CUSTOMER chose it — an AI provider they may hold the key for, their Stripe,
            their Xero, their own mail server. The suppliers *we* chose (hosting, compute, CDN, network) are never named:
            the customer bought hosting and never picked them, so naming one leaks our supply chain, teaches them a vendor
            to blame, and gives them nothing they can act on. The registry behind this is default-deny, so an unregistered
            vendor is silent rather than exposed.
        refusal (Refusal | Unset): A refusal's message KEY and the values its sentence interpolates, so the surface that
            has the reader's locale renders it — `CLAUDE.md` §2.7/§2.19 ("no hardcoded user-facing strings", "no English-
            only anything ever ships").

            ⭐ The seam is §57's, reused rather than reinvented: the engine decides a key plus parameters and the client
            renders `t(key, params)` from its own catalogue, exactly as it already does for `VendorFailure.message_key`. The
            engine does not know the reader's locale — a refusal is raised deep in a service, sometimes inside a Temporal
            activity with no request at all — so it must not try to translate.

            ⛔ A key this client does not carry falls back to the envelope's English `message` rather than rendering raw,
            which is why a new engine key can never put `refusal.compute.someNewThing` on a customer's screen.
        payment (PaymentStep | Unset): The order a one-click purchase was placed as, waiting for an on-session payment
            (Q225). Settle it with `payOrder` (a card, with `gateway`), `openPayPalOrder` + `capturePayPalOrder`, or the
            crypto invoice `payOrder` opens; read its total and tax from `getOrder`. Closing the step without paying may be
            reported with `reportOrderPaymentStepAbandoned`.
        credits_offer (CreditsOffer | Unset): The priced offer to run ONE paused AI action on Zinn® credits instead of
            the customer's broken own key (owner ruling P4-090: pause, explain, offer with the cost shown; never spend
            without a yes).
        dependants (ConnectionDependants | Unset): What disconnecting a connected account would affect (P4-091). No list
            is capped.
    """

    code: str
    message: str
    request_id: str
    details: list[ErrorDetail] | Unset = UNSET
    failure: VendorFailure | Unset = UNSET
    refusal: Refusal | Unset = UNSET
    payment: PaymentStep | Unset = UNSET
    credits_offer: CreditsOffer | Unset = UNSET
    dependants: ConnectionDependants | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        message = self.message

        request_id = self.request_id

        details: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.details, Unset):
            details = []
            for details_item_data in self.details:
                details_item = details_item_data.to_dict()
                details.append(details_item)

        failure: dict[str, Any] | Unset = UNSET
        if not isinstance(self.failure, Unset):
            failure = self.failure.to_dict()

        refusal: dict[str, Any] | Unset = UNSET
        if not isinstance(self.refusal, Unset):
            refusal = self.refusal.to_dict()

        payment: dict[str, Any] | Unset = UNSET
        if not isinstance(self.payment, Unset):
            payment = self.payment.to_dict()

        credits_offer: dict[str, Any] | Unset = UNSET
        if not isinstance(self.credits_offer, Unset):
            credits_offer = self.credits_offer.to_dict()

        dependants: dict[str, Any] | Unset = UNSET
        if not isinstance(self.dependants, Unset):
            dependants = self.dependants.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "message": message,
                "request_id": request_id,
            }
        )
        if details is not UNSET:
            field_dict["details"] = details
        if failure is not UNSET:
            field_dict["failure"] = failure
        if refusal is not UNSET:
            field_dict["refusal"] = refusal
        if payment is not UNSET:
            field_dict["payment"] = payment
        if credits_offer is not UNSET:
            field_dict["credits_offer"] = credits_offer
        if dependants is not UNSET:
            field_dict["dependants"] = dependants

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.connection_dependants import ConnectionDependants  # noqa: PLC0415
        from ..models.credits_offer import CreditsOffer  # noqa: PLC0415
        from ..models.error_detail import ErrorDetail  # noqa: PLC0415
        from ..models.payment_step import PaymentStep  # noqa: PLC0415
        from ..models.refusal import Refusal  # noqa: PLC0415
        from ..models.vendor_failure import VendorFailure  # noqa: PLC0415

        d = dict(src_dict)
        code = d.pop("code")

        message = d.pop("message")

        request_id = d.pop("request_id")

        _details = d.pop("details", UNSET)
        details: list[ErrorDetail] | Unset = UNSET
        if _details is not UNSET:
            details = []
            for details_item_data in _details:
                details_item = ErrorDetail.from_dict(details_item_data)

                details.append(details_item)

        _failure = d.pop("failure", UNSET)
        failure: VendorFailure | Unset
        if isinstance(_failure, Unset):
            failure = UNSET
        else:
            failure = VendorFailure.from_dict(_failure)

        _refusal = d.pop("refusal", UNSET)
        refusal: Refusal | Unset
        if isinstance(_refusal, Unset):
            refusal = UNSET
        else:
            refusal = Refusal.from_dict(_refusal)

        _payment = d.pop("payment", UNSET)
        payment: PaymentStep | Unset
        if isinstance(_payment, Unset):
            payment = UNSET
        else:
            payment = PaymentStep.from_dict(_payment)

        _credits_offer = d.pop("credits_offer", UNSET)
        credits_offer: CreditsOffer | Unset
        if isinstance(_credits_offer, Unset):
            credits_offer = UNSET
        else:
            credits_offer = CreditsOffer.from_dict(_credits_offer)

        _dependants = d.pop("dependants", UNSET)
        dependants: ConnectionDependants | Unset
        if isinstance(_dependants, Unset):
            dependants = UNSET
        else:
            dependants = ConnectionDependants.from_dict(_dependants)

        error_error = cls(
            code=code,
            message=message,
            request_id=request_id,
            details=details,
            failure=failure,
            refusal=refusal,
            payment=payment,
            credits_offer=credits_offer,
            dependants=dependants,
        )

        error_error.additional_properties = d
        return error_error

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
