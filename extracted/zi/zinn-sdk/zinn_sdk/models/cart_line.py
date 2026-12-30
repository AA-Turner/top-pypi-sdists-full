from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.line_kind import LineKind
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.cart_line_metadata import CartLineMetadata
    from ..models.money_amount import MoneyAmount


T = TypeVar("T", bound="CartLine")


@_attrs_define
class CartLine:
    """One priced line in a cart. `registrar_cost` and a premium line's wholesale quote (both margin audit) are never
    exposed.

        Attributes:
            id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
            kind (LineKind): What a cart/order line buys.
            unit_amount_minor (int):
            currency (str): ISO 4217 currency code (money is minor units + this code). Example: USD.
            line_total_minor (int): unit − discount + tax (tax is zero until checkout).
            listed_amount_minor (int | None | Unset): On a marketplace line CHARGED in EUR/GBP, the listed USD price (minor
                units) it was converted from at the locked rate; null on every other line.
            listed_currency (None | str | Unset): The listing currency (`USD`) when `listed_amount_minor` is set, else null.
            prepaid_term_months (int | Unset): SEOUPFRONT: the months `unit_amount_minor` pays for at once; `1` on a line
                that is not prepaid.
            domain_name (None | str | Unset):
            tld (None | str | Unset):
            period_years (int | None | Unset):
            privacy (bool | Unset):
            auto_renew (bool | Unset):
            renew_price (MoneyAmount | None | Unset): What ONE more year of this premium name costs, in the line's currency:
                its own renewal price, which is not its purchase price. Null on every ordinary line.
            is_premium (bool | Unset): This line is bound to a live per-name registrar quote rather than to the TLD
                catalogue. Its price expires with the availability token it was bought under, so a UI should treat it as time-
                limited and re-search rather than assume it can sit in a basket indefinitely.
            included_domain_applied (bool | Unset): Whether this domain line was priced free against the plan's
                `included_domains` allowance (the free first year a yearly hosting plan grants). The signed-in mirror of
                `PublicCartItem.included_domain_applied`: a basket says "first year included with your plan" on this line rather
                than a bare 0.00. Branch on this, never on "discounted to zero" (a coupon can zero a line too). `false` on every
                other kind.
            plan_version_id (None | Unset | UUID):
            listing_package_id (None | Unset | UUID): The marketplace package a `marketplace_package` line buys. Echoed so a
                basket can link back to the Zinn® it came from — the line's `description` is a snapshot taken at capture, this
                is the identity.
            extra_code (str | Unset): The service an `extra` line buys; `""` on every other kind. Exposed for the reason
                `listing_package_id` is: `description` is a snapshot taken at capture and this is the identity, so a basket can
                link the row back to what it sells.
            discount_minor (int | Unset):
            interval (str | Unset): The billing interval a plan-backed line recurs on — empty on a line that does not recur
                (every domain kind, which carries `period_years` instead). Exposed because a basket that cannot say whether a
                figure is per month or per year is asking the customer to guess.
            metadata (CartLineMetadata | Unset): The line's configuration. On a `compute_server` line it is the order
                config, and its `spec` is the opaque `sz-…` size id — never the supplier's machine code (SUPPLYCHK: server
                suppliers are never shown to customers). **:** on a storage or bandwidth pack `extra` line for a site whose plan
                renews before a full month, `prorated` is `{list_minor, renews_on}`: the line is charged from today to
                `renews_on` (the plan's renewal day), exactly what `purchaseExtra` charges for the same pack on the same day,
                and the pack then renews at `list_minor` a month on that day. Server-computed on every read; a client-sent
                `prorated` is discarded. **`notice`** is a keyed refusal the basket must show on the line: an add-on no longer
                sold, or a domain line whose `period_years` is under the registry's minimum term. The latter is
                `refusal.domains.termBelowMinimum` with that minimum and its price, the same sentence checkout refuses with. The
                server never changes the term itself.
    """

    id: UUID
    kind: LineKind
    unit_amount_minor: int
    currency: str
    line_total_minor: int
    listed_amount_minor: int | None | Unset = UNSET
    listed_currency: None | str | Unset = UNSET
    prepaid_term_months: int | Unset = UNSET
    domain_name: None | str | Unset = UNSET
    tld: None | str | Unset = UNSET
    period_years: int | None | Unset = UNSET
    privacy: bool | Unset = UNSET
    auto_renew: bool | Unset = UNSET
    renew_price: MoneyAmount | None | Unset = UNSET
    is_premium: bool | Unset = UNSET
    included_domain_applied: bool | Unset = UNSET
    plan_version_id: None | Unset | UUID = UNSET
    listing_package_id: None | Unset | UUID = UNSET
    extra_code: str | Unset = UNSET
    discount_minor: int | Unset = UNSET
    interval: str | Unset = UNSET
    metadata: CartLineMetadata | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.money_amount import MoneyAmount  # noqa: PLC0415

        id = str(self.id)

        kind = self.kind.value

        unit_amount_minor = self.unit_amount_minor

        currency = self.currency

        line_total_minor = self.line_total_minor

        listed_amount_minor: int | None | Unset
        if isinstance(self.listed_amount_minor, Unset):
            listed_amount_minor = UNSET
        else:
            listed_amount_minor = self.listed_amount_minor

        listed_currency: None | str | Unset
        if isinstance(self.listed_currency, Unset):
            listed_currency = UNSET
        else:
            listed_currency = self.listed_currency

        prepaid_term_months = self.prepaid_term_months

        domain_name: None | str | Unset
        if isinstance(self.domain_name, Unset):
            domain_name = UNSET
        else:
            domain_name = self.domain_name

        tld: None | str | Unset
        if isinstance(self.tld, Unset):
            tld = UNSET
        else:
            tld = self.tld

        period_years: int | None | Unset
        if isinstance(self.period_years, Unset):
            period_years = UNSET
        else:
            period_years = self.period_years

        privacy = self.privacy

        auto_renew = self.auto_renew

        renew_price: dict[str, Any] | None | Unset
        if isinstance(self.renew_price, Unset):
            renew_price = UNSET
        elif isinstance(self.renew_price, MoneyAmount):
            renew_price = self.renew_price.to_dict()
        else:
            renew_price = self.renew_price

        is_premium = self.is_premium

        included_domain_applied = self.included_domain_applied

        plan_version_id: None | str | Unset
        if isinstance(self.plan_version_id, Unset):
            plan_version_id = UNSET
        elif isinstance(self.plan_version_id, UUID):
            plan_version_id = str(self.plan_version_id)
        else:
            plan_version_id = self.plan_version_id

        listing_package_id: None | str | Unset
        if isinstance(self.listing_package_id, Unset):
            listing_package_id = UNSET
        elif isinstance(self.listing_package_id, UUID):
            listing_package_id = str(self.listing_package_id)
        else:
            listing_package_id = self.listing_package_id

        extra_code = self.extra_code

        discount_minor = self.discount_minor

        interval = self.interval

        metadata: dict[str, Any] | Unset = UNSET
        if not isinstance(self.metadata, Unset):
            metadata = self.metadata.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "unit_amount_minor": unit_amount_minor,
                "currency": currency,
                "line_total_minor": line_total_minor,
            }
        )
        if listed_amount_minor is not UNSET:
            field_dict["listed_amount_minor"] = listed_amount_minor
        if listed_currency is not UNSET:
            field_dict["listed_currency"] = listed_currency
        if prepaid_term_months is not UNSET:
            field_dict["prepaid_term_months"] = prepaid_term_months
        if domain_name is not UNSET:
            field_dict["domain_name"] = domain_name
        if tld is not UNSET:
            field_dict["tld"] = tld
        if period_years is not UNSET:
            field_dict["period_years"] = period_years
        if privacy is not UNSET:
            field_dict["privacy"] = privacy
        if auto_renew is not UNSET:
            field_dict["auto_renew"] = auto_renew
        if renew_price is not UNSET:
            field_dict["renew_price"] = renew_price
        if is_premium is not UNSET:
            field_dict["is_premium"] = is_premium
        if included_domain_applied is not UNSET:
            field_dict["included_domain_applied"] = included_domain_applied
        if plan_version_id is not UNSET:
            field_dict["plan_version_id"] = plan_version_id
        if listing_package_id is not UNSET:
            field_dict["listing_package_id"] = listing_package_id
        if extra_code is not UNSET:
            field_dict["extra_code"] = extra_code
        if discount_minor is not UNSET:
            field_dict["discount_minor"] = discount_minor
        if interval is not UNSET:
            field_dict["interval"] = interval
        if metadata is not UNSET:
            field_dict["metadata"] = metadata

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.cart_line_metadata import CartLineMetadata  # noqa: PLC0415
        from ..models.money_amount import MoneyAmount  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = LineKind(d.pop("kind"))

        unit_amount_minor = d.pop("unit_amount_minor")

        currency = d.pop("currency")

        line_total_minor = d.pop("line_total_minor")

        def _parse_listed_amount_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        listed_amount_minor = _parse_listed_amount_minor(d.pop("listed_amount_minor", UNSET))

        def _parse_listed_currency(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        listed_currency = _parse_listed_currency(d.pop("listed_currency", UNSET))

        prepaid_term_months = d.pop("prepaid_term_months", UNSET)

        def _parse_domain_name(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        domain_name = _parse_domain_name(d.pop("domain_name", UNSET))

        def _parse_tld(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        tld = _parse_tld(d.pop("tld", UNSET))

        def _parse_period_years(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        period_years = _parse_period_years(d.pop("period_years", UNSET))

        privacy = d.pop("privacy", UNSET)

        auto_renew = d.pop("auto_renew", UNSET)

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

        is_premium = d.pop("is_premium", UNSET)

        included_domain_applied = d.pop("included_domain_applied", UNSET)

        def _parse_plan_version_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                plan_version_id_type_0 = UUID(data)

                return plan_version_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        plan_version_id = _parse_plan_version_id(d.pop("plan_version_id", UNSET))

        def _parse_listing_package_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                listing_package_id_type_0 = UUID(data)

                return listing_package_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        listing_package_id = _parse_listing_package_id(d.pop("listing_package_id", UNSET))

        extra_code = d.pop("extra_code", UNSET)

        discount_minor = d.pop("discount_minor", UNSET)

        interval = d.pop("interval", UNSET)

        _metadata = d.pop("metadata", UNSET)
        metadata: CartLineMetadata | Unset
        if isinstance(_metadata, Unset):
            metadata = UNSET
        else:
            metadata = CartLineMetadata.from_dict(_metadata)

        cart_line = cls(
            id=id,
            kind=kind,
            unit_amount_minor=unit_amount_minor,
            currency=currency,
            line_total_minor=line_total_minor,
            listed_amount_minor=listed_amount_minor,
            listed_currency=listed_currency,
            prepaid_term_months=prepaid_term_months,
            domain_name=domain_name,
            tld=tld,
            period_years=period_years,
            privacy=privacy,
            auto_renew=auto_renew,
            renew_price=renew_price,
            is_premium=is_premium,
            included_domain_applied=included_domain_applied,
            plan_version_id=plan_version_id,
            listing_package_id=listing_package_id,
            extra_code=extra_code,
            discount_minor=discount_minor,
            interval=interval,
            metadata=metadata,
        )

        cart_line.additional_properties = d
        return cart_line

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
