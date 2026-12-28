from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.public_tld_price_row_category import PublicTldPriceRowCategory
from ..models.public_tld_price_row_related_kind_type_0 import PublicTldPriceRowRelatedKindType0
from ..models.public_tld_price_row_transfer_grants_year_source import PublicTldPriceRowTransferGrantsYearSource
from ..models.public_tld_price_row_transfer_term_type_1 import PublicTldPriceRowTransferTermType1
from ..models.public_tld_price_row_transfer_term_type_2_type_1 import PublicTldPriceRowTransferTermType2Type1
from ..models.public_tld_price_row_transfer_term_type_3_type_1 import PublicTldPriceRowTransferTermType3Type1
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.money_amount import MoneyAmount


T = TypeVar("T", bound="PublicTldPriceRow")


@_attrs_define
class PublicTldPriceRow:
    """One catalogue row as an anonymous visitor sees it, and retired `listTldPricing` the only public projection of one.
    It is a **superset** of the authenticated `TldPrice` row rather than a reuse of it: the `/[locale]/domains/{tld}`
    landing family is generated from this response, so a row carries the registry policy a per-TLD page has to state in
    prose. The registrar wholesale is never present, on any field.

        Attributes:
            tld (str): The label with no leading dot. Example: co.uk.
            transfer_free (bool): A transfer in costs the visitor nothing under the live free-transfer offer: our cost for
                this extension is within the offer's ceiling, the extension is not premium and it can be transferred. The cart
                applies the same rule, so a surface may show "Free" beside the standard `transfer` price. `false` when no offer
                is live. A boolean on purpose: the amount payable above the ceiling would reveal our wholesale cost.
            sellable (bool): All three operations are priced, so this row can be quoted end to end. Stated once here rather
                than re-derived by every consumer.
            is_premium (bool): Priced live per name by the registry, so the table price is indicative.
            category (PublicTldPriceRowCategory):
            popularity (int): Ranking key — higher is more popular, 0 is unranked. Never a claim.
            privacy_supported (bool):
            restore_supported (bool):
            idn_supported (bool): Whether the registry accepts internationalised (non-ASCII) labels.
            transfer_grants_year (bool | None): Whether an inbound transfer ADDS a year to the expiry. ⛔ `null` means
                **unknown, not "no"**: ICANN's Transfer Policy makes this true for every gTLD, but each country registry sets
                its own rule (`.uk` keeps the existing expiry, `.co` and `.io` add a year), read from the registrar's page for
                the extension. Render the "+1 year" line only on `true` — rendering `null` as a free year is a promise that will
                not be kept. `transfer_grants_year_source` says which rung answered, so `null` is distinguishable from a stated
                `false`.
            transfer_grants_year_source (PublicTldPriceRowTransferGrantsYearSource): Where `transfer_grants_year` came from.
                `registrar_feed` = a registrar stated it for this extension in its catalogue feed; `registrar_docs` = on its
                page for the extension; `icann_gtld_policy` = derived from the gTLD registry class; `registry_policy_unknown` =
                nobody has told us, so the value is `null`.
            transfer_supported (bool): Whether an inbound transfer is possible at all on this extension. A transfer
                promotion has nothing to offer where this is `false`; `transfer` (the price) and `sellable` say whether it can
                also be quoted.
            requires_local_presence (bool): The registry demands a local presence or trustee service beyond a contact
                address — a chargeable extra, not a refusal.
            local_presence_available (bool): A paid registry trustee (local-presence service) is sold for this extension:
                the registrar offers one AND a priced row exists. `false` means no trustee may be claimed on a page about it;
                `requires_local_presence` alone does not mean one can be bought.
            eligible_countries (list[str]): ISO-3166 alpha-2 countries a registrant must be in. **Empty means anyone,
                anywhere** — it is not "unknown". A checkout that ignores this sells a name the registry rejects after the money
                has moved.
            min_years (int):
            max_years (int):
            default_years (int):
            register (MoneyAmount | None | Unset): First-year registration, USD. `null` when the registrar does not price
                the operation — never `0`, which on a price table is a false quote rather than a missing value.
            renew (MoneyAmount | None | Unset):
            transfer (MoneyAmount | None | Unset): The extension's standard transfer price, USD, before any free-transfer
                offer. `null` when this extension cannot be transferred to us (`transfer_supported: false`).
            transfer_term (None | PublicTldPriceRowTransferTermType1 | PublicTldPriceRowTransferTermType2Type1 |
                PublicTldPriceRowTransferTermType3Type1 | Unset): What the registry does with the expiry date when the transfer
                completes, as the registrar states it for this extension. `extends`: one year is added. `unchanged`: the current
                expiry date stays. `restarts`: a new one-year term starts on the transfer day, so any longer time already paid
                for is lost. `null`: the registrar states nothing.
            transfer_max_days (int | None | Unset): The longest a transfer of this extension takes, in days, as the
                registrar states it; `0` means it completes at once. `null`: the registrar states nothing.
            related_kind (None | PublicTldPriceRowRelatedKindType0 | Unset): Why this extension is offered beside the one
                that was searched. Present and non-null only on a `related` row. A machine value — every surface maps it to its
                own localized sentence.
    """

    tld: str
    transfer_free: bool
    sellable: bool
    is_premium: bool
    category: PublicTldPriceRowCategory
    popularity: int
    privacy_supported: bool
    restore_supported: bool
    idn_supported: bool
    transfer_grants_year: bool | None
    transfer_grants_year_source: PublicTldPriceRowTransferGrantsYearSource
    transfer_supported: bool
    requires_local_presence: bool
    local_presence_available: bool
    eligible_countries: list[str]
    min_years: int
    max_years: int
    default_years: int
    register: MoneyAmount | None | Unset = UNSET
    renew: MoneyAmount | None | Unset = UNSET
    transfer: MoneyAmount | None | Unset = UNSET
    transfer_term: (
        None
        | PublicTldPriceRowTransferTermType1
        | PublicTldPriceRowTransferTermType2Type1
        | PublicTldPriceRowTransferTermType3Type1
        | Unset
    ) = UNSET
    transfer_max_days: int | None | Unset = UNSET
    related_kind: None | PublicTldPriceRowRelatedKindType0 | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.money_amount import MoneyAmount  # noqa: PLC0415

        tld = self.tld

        transfer_free = self.transfer_free

        sellable = self.sellable

        is_premium = self.is_premium

        category = self.category.value

        popularity = self.popularity

        privacy_supported = self.privacy_supported

        restore_supported = self.restore_supported

        idn_supported = self.idn_supported

        transfer_grants_year: bool | None
        transfer_grants_year = self.transfer_grants_year

        transfer_grants_year_source = self.transfer_grants_year_source.value

        transfer_supported = self.transfer_supported

        requires_local_presence = self.requires_local_presence

        local_presence_available = self.local_presence_available

        eligible_countries = self.eligible_countries

        min_years = self.min_years

        max_years = self.max_years

        default_years = self.default_years

        register: dict[str, Any] | None | Unset
        if isinstance(self.register, Unset):
            register = UNSET
        elif isinstance(self.register, MoneyAmount):
            register = self.register.to_dict()
        else:
            register = self.register

        renew: dict[str, Any] | None | Unset
        if isinstance(self.renew, Unset):
            renew = UNSET
        elif isinstance(self.renew, MoneyAmount):
            renew = self.renew.to_dict()
        else:
            renew = self.renew

        transfer: dict[str, Any] | None | Unset
        if isinstance(self.transfer, Unset):
            transfer = UNSET
        elif isinstance(self.transfer, MoneyAmount):
            transfer = self.transfer.to_dict()
        else:
            transfer = self.transfer

        transfer_term: None | str | Unset
        if isinstance(self.transfer_term, Unset):
            transfer_term = UNSET
        elif isinstance(self.transfer_term, PublicTldPriceRowTransferTermType1):
            transfer_term = self.transfer_term.value
        elif isinstance(self.transfer_term, PublicTldPriceRowTransferTermType2Type1):
            transfer_term = self.transfer_term.value
        elif isinstance(self.transfer_term, PublicTldPriceRowTransferTermType3Type1):
            transfer_term = self.transfer_term.value
        else:
            transfer_term = self.transfer_term

        transfer_max_days: int | None | Unset
        if isinstance(self.transfer_max_days, Unset):
            transfer_max_days = UNSET
        else:
            transfer_max_days = self.transfer_max_days

        related_kind: None | str | Unset
        if isinstance(self.related_kind, Unset):
            related_kind = UNSET
        elif isinstance(self.related_kind, PublicTldPriceRowRelatedKindType0):
            related_kind = self.related_kind.value
        else:
            related_kind = self.related_kind

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "tld": tld,
                "transfer_free": transfer_free,
                "sellable": sellable,
                "is_premium": is_premium,
                "category": category,
                "popularity": popularity,
                "privacy_supported": privacy_supported,
                "restore_supported": restore_supported,
                "idn_supported": idn_supported,
                "transfer_grants_year": transfer_grants_year,
                "transfer_grants_year_source": transfer_grants_year_source,
                "transfer_supported": transfer_supported,
                "requires_local_presence": requires_local_presence,
                "local_presence_available": local_presence_available,
                "eligible_countries": eligible_countries,
                "min_years": min_years,
                "max_years": max_years,
                "default_years": default_years,
            }
        )
        if register is not UNSET:
            field_dict["register"] = register
        if renew is not UNSET:
            field_dict["renew"] = renew
        if transfer is not UNSET:
            field_dict["transfer"] = transfer
        if transfer_term is not UNSET:
            field_dict["transfer_term"] = transfer_term
        if transfer_max_days is not UNSET:
            field_dict["transfer_max_days"] = transfer_max_days
        if related_kind is not UNSET:
            field_dict["related_kind"] = related_kind

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.money_amount import MoneyAmount  # noqa: PLC0415

        d = dict(src_dict)
        tld = d.pop("tld")

        transfer_free = d.pop("transfer_free")

        sellable = d.pop("sellable")

        is_premium = d.pop("is_premium")

        category = PublicTldPriceRowCategory(d.pop("category"))

        popularity = d.pop("popularity")

        privacy_supported = d.pop("privacy_supported")

        restore_supported = d.pop("restore_supported")

        idn_supported = d.pop("idn_supported")

        def _parse_transfer_grants_year(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        transfer_grants_year = _parse_transfer_grants_year(d.pop("transfer_grants_year"))

        transfer_grants_year_source = PublicTldPriceRowTransferGrantsYearSource(d.pop("transfer_grants_year_source"))

        transfer_supported = d.pop("transfer_supported")

        requires_local_presence = d.pop("requires_local_presence")

        local_presence_available = d.pop("local_presence_available")

        eligible_countries = cast(list[str], d.pop("eligible_countries"))

        min_years = d.pop("min_years")

        max_years = d.pop("max_years")

        default_years = d.pop("default_years")

        def _parse_register(data: object) -> MoneyAmount | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                register_type_0 = MoneyAmount.from_dict(data)

                return register_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MoneyAmount | None | Unset, data)

        register = _parse_register(d.pop("register", UNSET))

        def _parse_renew(data: object) -> MoneyAmount | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                renew_type_0 = MoneyAmount.from_dict(data)

                return renew_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MoneyAmount | None | Unset, data)

        renew = _parse_renew(d.pop("renew", UNSET))

        def _parse_transfer(data: object) -> MoneyAmount | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                transfer_type_0 = MoneyAmount.from_dict(data)

                return transfer_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MoneyAmount | None | Unset, data)

        transfer = _parse_transfer(d.pop("transfer", UNSET))

        def _parse_transfer_term(
            data: object,
        ) -> (
            None
            | PublicTldPriceRowTransferTermType1
            | PublicTldPriceRowTransferTermType2Type1
            | PublicTldPriceRowTransferTermType3Type1
            | Unset
        ):
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                transfer_term_type_1 = PublicTldPriceRowTransferTermType1(data)

                return transfer_term_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                transfer_term_type_2_type_1 = PublicTldPriceRowTransferTermType2Type1(data)

                return transfer_term_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                transfer_term_type_3_type_1 = PublicTldPriceRowTransferTermType3Type1(data)

                return transfer_term_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                None
                | PublicTldPriceRowTransferTermType1
                | PublicTldPriceRowTransferTermType2Type1
                | PublicTldPriceRowTransferTermType3Type1
                | Unset,
                data,
            )

        transfer_term = _parse_transfer_term(d.pop("transfer_term", UNSET))

        def _parse_transfer_max_days(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        transfer_max_days = _parse_transfer_max_days(d.pop("transfer_max_days", UNSET))

        def _parse_related_kind(data: object) -> None | PublicTldPriceRowRelatedKindType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                related_kind_type_0 = PublicTldPriceRowRelatedKindType0(data)

                return related_kind_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | PublicTldPriceRowRelatedKindType0 | Unset, data)

        related_kind = _parse_related_kind(d.pop("related_kind", UNSET))

        public_tld_price_row = cls(
            tld=tld,
            transfer_free=transfer_free,
            sellable=sellable,
            is_premium=is_premium,
            category=category,
            popularity=popularity,
            privacy_supported=privacy_supported,
            restore_supported=restore_supported,
            idn_supported=idn_supported,
            transfer_grants_year=transfer_grants_year,
            transfer_grants_year_source=transfer_grants_year_source,
            transfer_supported=transfer_supported,
            requires_local_presence=requires_local_presence,
            local_presence_available=local_presence_available,
            eligible_countries=eligible_countries,
            min_years=min_years,
            max_years=max_years,
            default_years=default_years,
            register=register,
            renew=renew,
            transfer=transfer,
            transfer_term=transfer_term,
            transfer_max_days=transfer_max_days,
            related_kind=related_kind,
        )

        public_tld_price_row.additional_properties = d
        return public_tld_price_row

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
