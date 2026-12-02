from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.certificate_order_state import CertificateOrderState

if TYPE_CHECKING:
    from ..models.certificate_payment_order import CertificatePaymentOrder


T = TypeVar("T", bound="CertificateOrder")


@_attrs_define
class CertificateOrder:
    """One certificate ordered for this organisation.

    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        product_code (str): The stable machine key (`positive_ssl`). ⛔ Match on this, never on `product_name` — the name
            is the certificate authority's marketing string and can be corrected without the product changing.
        product_name (str): What the customer reads — the authority's own product name (`PositiveSSL`, `S/MIME
            Personal`, `Unified Communications Certificate (UCC)`). ⛔ Never a translation key: these are trademarks and are
            identical in all 58 locales. Falls back to `product_code` for a product an operator added without a name, which
            reads as an unfilled identifier rather than as a plausible product name (D19055/D19058).
        state (CertificateOrderState): ⛔⛔ **`awaiting_validation` means PAID AND NOT ISSUED.** The authority charges at
            order time and then waits for the customer to prove they control the domain. It is deliberately not folded into
            `pending`, which would read as "we are working on it" — an order in this state resolves only when a **human
            acts**, so a client must surface it and show `validation_instructions` rather than spin on it.
        common_name (str): The primary domain on the certificate.
        domains (list[str]): Additional names (SANs). Empty for a single-domain product.
        period_years (int):
        price_minor (int): What the customer is charged, frozen at order. A copy rather than a join, so an operator
            repricing the catalogue cannot move an existing bill.
        currency (str):
        validation_instructions (str): What the customer must still do, in the authority's own words. ⭐ Carried as text
            rather than parsed: every authority words it differently, and a half-parsed instruction is worse than none.
        certificate_pem (str): The issued certificate. ⭐ Public by nature — it is served to every visitor of the site —
            which is why it is returned here while its **private key never is**: a customer-generated CSR means the key
            never left their machine.
        chain_pem (str):
        message (str): Why it failed or was cancelled, in a sentence the customer reads.
        ordered_at (datetime.datetime | None):
        issued_at (datetime.datetime | None):
        expires_at (datetime.datetime | None):
        days_until_expiry (int | None): Whole days until `expires_at`, negative once it has lapsed. ⛔ `null` and `0` are
            DIFFERENT answers and a client must not collapse them: `null` means we could not read an expiry back from the
            authority, and rendering that as "expires today" would be a fabrication.
        renewable (bool): Whether to offer a re-order now — issued, inside the 30-day window, and with no renewal
            already in flight. ⛔ Computed here rather than left to a client to derive from `expires_at`: the "already
            renewing" half needs a query, and three clients deriving the window three ways is how one of them offers a
            second purchase.

            ⭐ An **expired** certificate is still `renewable`. The obvious reading of the window would switch the button off
            at the moment the customer needs it most — the site is already showing a browser warning and a new certificate
            is the only thing they want. The window has a near edge and no far edge.
        free_alternative_exists (bool): Whether Let's Encrypt issues this kind of certificate for nothing. Carried onto
            the renewal prompt for the same reason it is on the buy screen: say so **before** asking somebody to spend
            again.
        renewal_of (None | UUID): The order this one renews, so a client can show the chain.
        last_reminded_at (datetime.datetime | None): When the renewal sweep last REACHED this order — which is not the
            same as when it last emailed about it. ⛔ The sweep stamps this for every row it reaches **including the ones it
            refuses to spend on** for good standing (§2.46), so it is the only record that a suspended customer's
            certificate was seen at all. It answers the question a support conversation actually turns on — *"you never told
            me"* — with a date.
        payment_order (CertificatePaymentOrder | None): The order this certificate is paid through (F22). Ordering or
            renewing a certificate creates it, taxed, in `pending_payment` (a zero-total order is created `paid`); a client
            pays it through the shared payment dialog by `id`. ⛔⛔ The signing-request submit, which buys the certificate
            from the authority, is refused with `refusal.certificates.payFirst` until this order is paid (captured or
            settled, never merely authorised). `null` on an order made before certificates were paid through checkout; such
            an order is refused at submit too.
    """

    id: UUID
    product_code: str
    product_name: str
    state: CertificateOrderState
    common_name: str
    domains: list[str]
    period_years: int
    price_minor: int
    currency: str
    validation_instructions: str
    certificate_pem: str
    chain_pem: str
    message: str
    ordered_at: datetime.datetime | None
    issued_at: datetime.datetime | None
    expires_at: datetime.datetime | None
    days_until_expiry: int | None
    renewable: bool
    free_alternative_exists: bool
    renewal_of: None | UUID
    last_reminded_at: datetime.datetime | None
    payment_order: CertificatePaymentOrder | None

    def to_dict(self) -> dict[str, Any]:
        from ..models.certificate_payment_order import CertificatePaymentOrder  # noqa: PLC0415

        id = str(self.id)

        product_code = self.product_code

        product_name = self.product_name

        state = self.state.value

        common_name = self.common_name

        domains = self.domains

        period_years = self.period_years

        price_minor = self.price_minor

        currency = self.currency

        validation_instructions = self.validation_instructions

        certificate_pem = self.certificate_pem

        chain_pem = self.chain_pem

        message = self.message

        ordered_at: None | str
        if isinstance(self.ordered_at, datetime.datetime):
            ordered_at = self.ordered_at.isoformat()
        else:
            ordered_at = self.ordered_at

        issued_at: None | str
        if isinstance(self.issued_at, datetime.datetime):
            issued_at = self.issued_at.isoformat()
        else:
            issued_at = self.issued_at

        expires_at: None | str
        if isinstance(self.expires_at, datetime.datetime):
            expires_at = self.expires_at.isoformat()
        else:
            expires_at = self.expires_at

        days_until_expiry: int | None
        days_until_expiry = self.days_until_expiry

        renewable = self.renewable

        free_alternative_exists = self.free_alternative_exists

        renewal_of: None | str
        if isinstance(self.renewal_of, UUID):
            renewal_of = str(self.renewal_of)
        else:
            renewal_of = self.renewal_of

        last_reminded_at: None | str
        if isinstance(self.last_reminded_at, datetime.datetime):
            last_reminded_at = self.last_reminded_at.isoformat()
        else:
            last_reminded_at = self.last_reminded_at

        payment_order: dict[str, Any] | None
        if isinstance(self.payment_order, CertificatePaymentOrder):
            payment_order = self.payment_order.to_dict()
        else:
            payment_order = self.payment_order

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "product_code": product_code,
                "product_name": product_name,
                "state": state,
                "common_name": common_name,
                "domains": domains,
                "period_years": period_years,
                "price_minor": price_minor,
                "currency": currency,
                "validation_instructions": validation_instructions,
                "certificate_pem": certificate_pem,
                "chain_pem": chain_pem,
                "message": message,
                "ordered_at": ordered_at,
                "issued_at": issued_at,
                "expires_at": expires_at,
                "days_until_expiry": days_until_expiry,
                "renewable": renewable,
                "free_alternative_exists": free_alternative_exists,
                "renewal_of": renewal_of,
                "last_reminded_at": last_reminded_at,
                "payment_order": payment_order,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.certificate_payment_order import CertificatePaymentOrder  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        product_code = d.pop("product_code")

        product_name = d.pop("product_name")

        state = CertificateOrderState(d.pop("state"))

        common_name = d.pop("common_name")

        domains = cast(list[str], d.pop("domains"))

        period_years = d.pop("period_years")

        price_minor = d.pop("price_minor")

        currency = d.pop("currency")

        validation_instructions = d.pop("validation_instructions")

        certificate_pem = d.pop("certificate_pem")

        chain_pem = d.pop("chain_pem")

        message = d.pop("message")

        def _parse_ordered_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ordered_at_type_0 = datetime.datetime.fromisoformat(data)

                return ordered_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        ordered_at = _parse_ordered_at(d.pop("ordered_at"))

        def _parse_issued_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                issued_at_type_0 = datetime.datetime.fromisoformat(data)

                return issued_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        issued_at = _parse_issued_at(d.pop("issued_at"))

        def _parse_expires_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                expires_at_type_0 = datetime.datetime.fromisoformat(data)

                return expires_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        expires_at = _parse_expires_at(d.pop("expires_at"))

        def _parse_days_until_expiry(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        days_until_expiry = _parse_days_until_expiry(d.pop("days_until_expiry"))

        renewable = d.pop("renewable")

        free_alternative_exists = d.pop("free_alternative_exists")

        def _parse_renewal_of(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                renewal_of_type_1 = UUID(data)

                return renewal_of_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        renewal_of = _parse_renewal_of(d.pop("renewal_of"))

        def _parse_last_reminded_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_reminded_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_reminded_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_reminded_at = _parse_last_reminded_at(d.pop("last_reminded_at"))

        def _parse_payment_order(data: object) -> CertificatePaymentOrder | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                payment_order_type_1 = CertificatePaymentOrder.from_dict(data)

                return payment_order_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(CertificatePaymentOrder | None, data)

        payment_order = _parse_payment_order(d.pop("payment_order"))

        certificate_order = cls(
            id=id,
            product_code=product_code,
            product_name=product_name,
            state=state,
            common_name=common_name,
            domains=domains,
            period_years=period_years,
            price_minor=price_minor,
            currency=currency,
            validation_instructions=validation_instructions,
            certificate_pem=certificate_pem,
            chain_pem=chain_pem,
            message=message,
            ordered_at=ordered_at,
            issued_at=issued_at,
            expires_at=expires_at,
            days_until_expiry=days_until_expiry,
            renewable=renewable,
            free_alternative_exists=free_alternative_exists,
            renewal_of=renewal_of,
            last_reminded_at=last_reminded_at,
            payment_order=payment_order,
        )

        return certificate_order
