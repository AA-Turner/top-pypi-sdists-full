from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.email_marketing_us_registration import EmailMarketingUsRegistration
    from ..models.email_marketing_us_registration_state_quote_type_0 import EmailMarketingUsRegistrationStateQuoteType0


T = TypeVar("T", bound="EmailMarketingUsRegistrationState")


@_attrs_define
class EmailMarketingUsRegistrationState:
    """
    Attributes:
        credit_balance_usd_micros (int | None): The Zinn® credit the registration is paid from, as spendable now (bought
            credit; plan-included AI credit cannot pay for SMS). The page shows it beside the quote, with the shortfall and
            a top-up, so a submit is never made into a `no_credit` refusal (WALLETBILL1113). Null when no organisation is in
            scope.
        credit_topup_path (str): Dashboard path where Zinn® credit is bought.
        test_mode (bool):
        quote (EmailMarketingUsRegistrationStateQuoteType0 | None):
        registration (EmailMarketingUsRegistration | None):
        usecases (list[str]):
        entity_types (list[str]):
        verticals (list[str]):
    """

    credit_balance_usd_micros: int | None
    credit_topup_path: str
    test_mode: bool
    quote: EmailMarketingUsRegistrationStateQuoteType0 | None
    registration: EmailMarketingUsRegistration | None
    usecases: list[str]
    entity_types: list[str]
    verticals: list[str]

    def to_dict(self) -> dict[str, Any]:
        from ..models.email_marketing_us_registration import EmailMarketingUsRegistration  # noqa: PLC0415
        from ..models.email_marketing_us_registration_state_quote_type_0 import (
            EmailMarketingUsRegistrationStateQuoteType0,  # noqa: PLC0415
        )

        credit_balance_usd_micros: int | None
        credit_balance_usd_micros = self.credit_balance_usd_micros

        credit_topup_path = self.credit_topup_path

        test_mode = self.test_mode

        quote: dict[str, Any] | None
        if isinstance(self.quote, EmailMarketingUsRegistrationStateQuoteType0):
            quote = self.quote.to_dict()
        else:
            quote = self.quote

        registration: dict[str, Any] | None
        if isinstance(self.registration, EmailMarketingUsRegistration):
            registration = self.registration.to_dict()
        else:
            registration = self.registration

        usecases = self.usecases

        entity_types = self.entity_types

        verticals = self.verticals

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "credit_balance_usd_micros": credit_balance_usd_micros,
                "credit_topup_path": credit_topup_path,
                "test_mode": test_mode,
                "quote": quote,
                "registration": registration,
                "usecases": usecases,
                "entity_types": entity_types,
                "verticals": verticals,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_us_registration import EmailMarketingUsRegistration  # noqa: PLC0415
        from ..models.email_marketing_us_registration_state_quote_type_0 import (
            EmailMarketingUsRegistrationStateQuoteType0,  # noqa: PLC0415
        )

        d = dict(src_dict)

        def _parse_credit_balance_usd_micros(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        credit_balance_usd_micros = _parse_credit_balance_usd_micros(d.pop("credit_balance_usd_micros"))

        credit_topup_path = d.pop("credit_topup_path")

        test_mode = d.pop("test_mode")

        def _parse_quote(data: object) -> EmailMarketingUsRegistrationStateQuoteType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                quote_type_0 = EmailMarketingUsRegistrationStateQuoteType0.from_dict(data)

                return quote_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(EmailMarketingUsRegistrationStateQuoteType0 | None, data)

        quote = _parse_quote(d.pop("quote"))

        def _parse_registration(data: object) -> EmailMarketingUsRegistration | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                registration_type_1 = EmailMarketingUsRegistration.from_dict(data)

                return registration_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(EmailMarketingUsRegistration | None, data)

        registration = _parse_registration(d.pop("registration"))

        usecases = cast(list[str], d.pop("usecases"))

        entity_types = cast(list[str], d.pop("entity_types"))

        verticals = cast(list[str], d.pop("verticals"))

        email_marketing_us_registration_state = cls(
            credit_balance_usd_micros=credit_balance_usd_micros,
            credit_topup_path=credit_topup_path,
            test_mode=test_mode,
            quote=quote,
            registration=registration,
            usecases=usecases,
            entity_types=entity_types,
            verticals=verticals,
        )

        return email_marketing_us_registration_state
