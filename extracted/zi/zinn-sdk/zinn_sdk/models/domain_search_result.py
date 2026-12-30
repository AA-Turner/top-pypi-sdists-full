from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.domain_search_result_allowed_years_type_0 import DomainSearchResultAllowedYearsType0
    from ..models.domain_search_result_term_prices_item import DomainSearchResultTermPricesItem
    from ..models.money_amount import MoneyAmount


T = TypeVar("T", bound="DomainSearchResult")


@_attrs_define
class DomainSearchResult:
    """
    Attributes:
        fqdn (str):  Example: acme.com.
        available (bool):
        is_premium (bool): The registrar prices this exact name individually rather than from the TLD's catalogue. A
            premium name is **sellable**: its `price` is the live registrar quote plus our margin, and it is bound only for
            the `token`'s 5-minute TTL — after that the name must be searched again. Premium prices are never cached.
        allowed_years (DomainSearchResultAllowedYearsType0 | None | Unset): The registration terms (years) this name can
            be bought for — the extension's own range (one year for a premium quote). Null on a row that cannot be bought.
            The dashboard's and the basket's term pickers read it; nothing is typed.
        term_prices (list[DomainSearchResultTermPricesItem] | Unset): DOMPRICE (2026-12-09): the buyer's total for every
            allowed term, each exactly what the basket charges for that term. A multi-year registration is NOT the first-
            year price times the years: the registrar charges a multi-year create at the renewal rate, so year 1 is the
            dearer of register and renew and years 2..N are renew. Screens show these figures and never multiply `price`.
            Empty for a premium name (one year only) or a row that cannot be bought.
        renew_price (MoneyAmount | None | Unset): CHKWALK r31: what ONE year costs when the name renews, priced like the
            renewal invoice (the same overlays and reseller rate). `price` is the first year only; a screen labels the two
            ("first year" / "renews at") where they differ and never presents `price` as the yearly rate of a longer term
            (that is `term_prices`). For a premium name it is that name's own renewal price. Null where none is held.
        reason (None | str | Unset): Why it is unavailable/unsellable (e.g. `taken`, `not_offered`, `not_registrable`,
            `price_unavailable`, `manual_only` — the registry needs documents, a token or a licence that cannot be taken
            online, or is closed to new registrations; `getTldRequirements` says which); null when the name can be bought.
            `availability_unknown` is the THIRD state and is not a refusal: no source could say whether the name is
            registered (no registrar reachable, no RDAP service for that extension, a vendor timeout). It carries
            `available: false` and no `token`, so it can never enter a cart — but a client MUST render it as "we could not
            check, try again" and never as "taken", because a visitor told their name is gone abandons a name that may be
            free. `premium_quote_unavailable` means the registrar flagged the name premium but returned no figure — we
            decline rather than fall back to the catalogue price, which would sell a premium name at the ordinary rate.
            `idn_not_supported` means the name is internationalised (its `fqdn` is the A-label, `xn--…`) and this
            extension's registry does not accept its letters (`.co`, `.eu` for Turkish `ş`, for example): nobody owns it,
            the extension cannot hold it, so a client MUST NOT render it as "taken".
        price (MoneyAmount | None | Unset): The 1-year register sell price. For a premium name this is the registrar's
            live per-name quote plus margin, not a catalogue price. Null only when the name cannot be sold, in which case
            `reason` says why.
        token (None | str | Unset): The signed availability token to attach to a `domain_register` cart line. Present
            only for an available name in a TLD we offer. For a premium name it also carries the quote the price was bound
            to, which checkout re-verifies: a quote that has moved is a `409` and no charge, never a silent re-price.
        privacy_price (MoneyAmount | None | Unset): The WHOIS-privacy extra for this name's TLD, priced through the same
            overlay chain as the registration. Null where the registry sells no privacy product (Nominet's `.co.uk`), so a
            basket never offers a line item the registrar can only reject. Present on the search response rather than behind
            a second call because the buy decision and the extras decision are made on one screen — and a client must never
            invent an add-on price of its own.
        suggestion_kind (None | str | Unset): Why this name is being offered, set only on a row from `suggestDomains`.
            One of `brand_protection`, `regional`, `similar`, `popular`, or `null` on an ordinary search row. Described
            rather than declared as an `enum` because a nullable enum is the one shape Spectral's OAS ruleset cannot read.
            `brand_protection` — somebody else holding it could pass for you; `regional` — the extension that reads as local
            in the visitor's country; `similar` — the same commercial intent as the name they searched; `popular` — filler
            when the reasoned tiers do not fill the grid. A machine value: every surface renders its own localized sentence,
            because a grid of unexplained alternatives is a list, not an upsell.
    """

    fqdn: str
    available: bool
    is_premium: bool
    allowed_years: DomainSearchResultAllowedYearsType0 | None | Unset = UNSET
    term_prices: list[DomainSearchResultTermPricesItem] | Unset = UNSET
    renew_price: MoneyAmount | None | Unset = UNSET
    reason: None | str | Unset = UNSET
    price: MoneyAmount | None | Unset = UNSET
    token: None | str | Unset = UNSET
    privacy_price: MoneyAmount | None | Unset = UNSET
    suggestion_kind: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.domain_search_result_allowed_years_type_0 import DomainSearchResultAllowedYearsType0  # noqa: PLC0415
        from ..models.money_amount import MoneyAmount  # noqa: PLC0415

        fqdn = self.fqdn

        available = self.available

        is_premium = self.is_premium

        allowed_years: dict[str, Any] | None | Unset
        if isinstance(self.allowed_years, Unset):
            allowed_years = UNSET
        elif isinstance(self.allowed_years, DomainSearchResultAllowedYearsType0):
            allowed_years = self.allowed_years.to_dict()
        else:
            allowed_years = self.allowed_years

        term_prices: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.term_prices, Unset):
            term_prices = []
            for term_prices_item_data in self.term_prices:
                term_prices_item = term_prices_item_data.to_dict()
                term_prices.append(term_prices_item)

        renew_price: dict[str, Any] | None | Unset
        if isinstance(self.renew_price, Unset):
            renew_price = UNSET
        elif isinstance(self.renew_price, MoneyAmount):
            renew_price = self.renew_price.to_dict()
        else:
            renew_price = self.renew_price

        reason: None | str | Unset
        if isinstance(self.reason, Unset):
            reason = UNSET
        else:
            reason = self.reason

        price: dict[str, Any] | None | Unset
        if isinstance(self.price, Unset):
            price = UNSET
        elif isinstance(self.price, MoneyAmount):
            price = self.price.to_dict()
        else:
            price = self.price

        token: None | str | Unset
        if isinstance(self.token, Unset):
            token = UNSET
        else:
            token = self.token

        privacy_price: dict[str, Any] | None | Unset
        if isinstance(self.privacy_price, Unset):
            privacy_price = UNSET
        elif isinstance(self.privacy_price, MoneyAmount):
            privacy_price = self.privacy_price.to_dict()
        else:
            privacy_price = self.privacy_price

        suggestion_kind: None | str | Unset
        if isinstance(self.suggestion_kind, Unset):
            suggestion_kind = UNSET
        else:
            suggestion_kind = self.suggestion_kind

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "fqdn": fqdn,
                "available": available,
                "is_premium": is_premium,
            }
        )
        if allowed_years is not UNSET:
            field_dict["allowed_years"] = allowed_years
        if term_prices is not UNSET:
            field_dict["term_prices"] = term_prices
        if renew_price is not UNSET:
            field_dict["renew_price"] = renew_price
        if reason is not UNSET:
            field_dict["reason"] = reason
        if price is not UNSET:
            field_dict["price"] = price
        if token is not UNSET:
            field_dict["token"] = token
        if privacy_price is not UNSET:
            field_dict["privacy_price"] = privacy_price
        if suggestion_kind is not UNSET:
            field_dict["suggestion_kind"] = suggestion_kind

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.domain_search_result_allowed_years_type_0 import DomainSearchResultAllowedYearsType0  # noqa: PLC0415
        from ..models.domain_search_result_term_prices_item import DomainSearchResultTermPricesItem  # noqa: PLC0415
        from ..models.money_amount import MoneyAmount  # noqa: PLC0415

        d = dict(src_dict)
        fqdn = d.pop("fqdn")

        available = d.pop("available")

        is_premium = d.pop("is_premium")

        def _parse_allowed_years(data: object) -> DomainSearchResultAllowedYearsType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                allowed_years_type_0 = DomainSearchResultAllowedYearsType0.from_dict(data)

                return allowed_years_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(DomainSearchResultAllowedYearsType0 | None | Unset, data)

        allowed_years = _parse_allowed_years(d.pop("allowed_years", UNSET))

        _term_prices = d.pop("term_prices", UNSET)
        term_prices: list[DomainSearchResultTermPricesItem] | Unset = UNSET
        if _term_prices is not UNSET:
            term_prices = []
            for term_prices_item_data in _term_prices:
                term_prices_item = DomainSearchResultTermPricesItem.from_dict(term_prices_item_data)

                term_prices.append(term_prices_item)

        def _parse_renew_price(data: object) -> MoneyAmount | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                renew_price_type_0 = MoneyAmount.from_dict(data)

                return renew_price_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MoneyAmount | None | Unset, data)

        renew_price = _parse_renew_price(d.pop("renew_price", UNSET))

        def _parse_reason(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        reason = _parse_reason(d.pop("reason", UNSET))

        def _parse_price(data: object) -> MoneyAmount | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                price_type_0 = MoneyAmount.from_dict(data)

                return price_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MoneyAmount | None | Unset, data)

        price = _parse_price(d.pop("price", UNSET))

        def _parse_token(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        token = _parse_token(d.pop("token", UNSET))

        def _parse_privacy_price(data: object) -> MoneyAmount | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                privacy_price_type_0 = MoneyAmount.from_dict(data)

                return privacy_price_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MoneyAmount | None | Unset, data)

        privacy_price = _parse_privacy_price(d.pop("privacy_price", UNSET))

        def _parse_suggestion_kind(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        suggestion_kind = _parse_suggestion_kind(d.pop("suggestion_kind", UNSET))

        domain_search_result = cls(
            fqdn=fqdn,
            available=available,
            is_premium=is_premium,
            allowed_years=allowed_years,
            term_prices=term_prices,
            renew_price=renew_price,
            reason=reason,
            price=price,
            token=token,
            privacy_price=privacy_price,
            suggestion_kind=suggestion_kind,
        )

        domain_search_result.additional_properties = d
        return domain_search_result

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
