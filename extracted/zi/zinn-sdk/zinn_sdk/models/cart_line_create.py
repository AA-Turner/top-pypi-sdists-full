from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.billing_interval import BillingInterval
from ..models.registration_route_key import RegistrationRouteKey
from ..models.sellable_line_kind import SellableLineKind
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.cart_line_create_aged_destination import CartLineCreateAgedDestination
    from ..models.cart_line_create_requirements import CartLineCreateRequirements
    from ..models.compute_line_config import ComputeLineConfig
    from ..models.database_line_config import DatabaseLineConfig


T = TypeVar("T", bound="CartLineCreate")


@_attrs_define
class CartLineCreate:
    """
    Attributes:
        kind (SellableLineKind): The line kinds a cart will accept **today** — the write-side subset of `LineKind`.

            Narrower than `LineKind` on purpose. `LineKind` is what a line can *be* (a read
            shape, including values only historical rows carry); this is what the platform is
            willing to *sell*. `hosting_addon` is the difference: it is a valid `LineKind` and
            `POST /v1/carts/{cartId}/lines` answers **422** for it, because nothing provisions
            one. Adding a kind here without also giving it a fulfilment route fails the engine's
            `test_line_kind_fulfilment_routes` guard.

            `extra` joined this list on 2026-09-09 and it **reverses a recorded decision**: an
            addon used to be bought only from its own screen, deliberately, so that there was one
            purchase path for it. The owner then asked for addons on the order configuration page
            with a running total matching checkout to the minor unit, and those two requirements
            together make a basket line the only honest answer. There is still one constructor
            behind both doors, so it is not a second purchase path — only a second door.
        domain_name (str | Unset): Required for a domain line — the FULL name including its extension (`example.com`,
            matching `tld`); a bare label is refused with `422`.
        tld (str | Unset): Required for a domain line.
        period_years (int | Unset): Required for a register/transfer/renew line.
        held_line_id (None | Unset | UUID): Only on a `local_presence_addon` line bought on its own: the HELD order line
            (same org, same `domain_name`) the registry refused for a non-local owner. Paying the add-on releases that line
            and retries it at once.
        domain_id (None | Unset | UUID): DOMAINFEE. Only on a `domain_update_fee` line: this org's own registered domain
            whose registry charges for a nameserver change (see `getDomainUpdateFeeQuote`).
        confirm_mail_loss (bool | Unset): Only on a `domain_update_fee` line. Sell the change of the nameservers
            although mail records (MX, SPF, DMARC) of the domain are missing or could not be read there (otherwise refused
            with a 409 `refusal.dns.nameserversLoseMail` or `refusal.dns.nameserversMailUnchecked`). Send it only after the
            owner of the domain agreed. `force` never implies it. Optional; false when omitted.
        nameservers (list[str] | Unset): DOMAINFEE. Only on a `domain_update_fee` line: the 2-13 nameservers the paid
            change sets, validated as the nameserver endpoint validates them. Submitted once paid.
        privacy (bool | Unset):  Default: True.
        auto_renew (bool | Unset):  Default: True.
        availability_token (str | Unset): The signed token from `searchDomains` for this exact name. Optional: an
            ordinary name prices from the TLD catalogue without one. It is **required to buy a premium name**, because a
            premium price is a live per-name registrar quote that exists nowhere but in the token — a premium name added
            without one is refused rather than sold at the catalogue rate.
        auth_code (str | Unset): The EPP/authorization code issued by the registrar the domain is currently held at.
            **Required for a `domain_transfer` line** — no registry will initiate a transfer without it, so a line without
            one is refused rather than sold and then failed days later by a workflow polling a transfer nobody could have
            accepted. Exception: a registrar-tag registry (Nominet, `.uk`; the pre-flight row says `transfer_method:
            registrar_tag`) has no code, and its line is accepted without one.

            Write-only and never echoed: it is a live credential that authorizes moving the domain, so it is written
            straight to the secret store and only an opaque reference is retained.
        registrar_route (RegistrationRouteKey | Unset): Which registrar buys the name. `default` is the organisation's
            own registrar connection and behaves exactly as it always has. `cloudflare` is an additional, deliberately-
            chosen route: it is cheaper at wholesale, and it **locks the domain to Cloudflare nameservers** for as long as
            we hold it, which is why the customer picks it rather than a balancer picking for them.
        plan_version_id (None | Unset | UUID): Required for a `hosting_plan` line — the immutable plan version to bill.
        extra_code (str | Unset): The catalogue code of the service an `extra` line buys. Required for that kind and
            meaningless on any other.

            Which addons a cart may buy is validated against **its own plan line**, not against anything the client says:
            eligibility is a fact about the basket (`Extra.product_lines`), so a PBN-only service cannot be bought on a
            mainstream basket by asking nicely.
        aged_domain_id (None | Unset | UUID): Required for an `aged_domain` line — an aged domain on sale
            (`listAgedDomains`). Priced at the catalogue's supplier list price, no markup; a USD price is charged in EUR/GBP
            at the marketplace's signed locked rate. A domain no longer for sale, above the self-serve ceiling ("handled
            personally") or a paused shop is a `422`. Placement additionally needs a FRESH live check (`checkAgedDomain`) —
            see `checkoutCart`'s 409 codes.
        aged_destination (CartLineCreateAgedDestination | Unset): Where the bought aged domain goes, asked in the
            checkout so staff never have to ask: `zinn` (moved into your Zinn® account automatically with the transfer code;
            the default; the basket adds an `aged_domain_transfer` fee line at our standard transfer-in price for the TLD,
            which includes a year's renewal) or `code` (the transfer code is sent to you; no fee). A TLD with no transfer
            price is switched to `code` on the next basket read and its line metadata carries `code_only: true`. AGEDORDER
            r6: `registrar` (your own registrar account) is refused with a 422. IDDOMAINS: a `.id` name (incl. `.co.id`,
            `.my.id`,...) is always `managed` — we hold it for you in our managed account, it shows in your My domains with
            its DNS, nameservers are changed on request and we renew it (auto-renew on). Any other kind sent for a `.id`
            name is switched to `managed` on the next basket read (line metadata `managed_only: true`); `managed` for a
            non-`.id` name is a 422.
        listing_package_id (None | Unset | UUID): Required for a `marketplace_package` line — the package on a **live**
            listing being bought. The price is the seller's and is re-read on every basket read, so a client-sent amount is
            ignored. A paused listing, an inactive package, a currency other than the basket's, or your own Zinn® are each a
            `422` naming the reason.
        requirements (CartLineCreateRequirements | Unset): The buyer's brief for a `marketplace_package` line, answered
            BEFORE paying, as `{key: value}` against the listing's questions (`MarketplacePublicListing.requirements`). A
            missing required answer, an unknown question or a value of the wrong kind is a `422` before any order exists. On
            payment the brief is submitted to the sale and the seller's delivery clock starts at once. Ignored on any other
            line kind.
        interval (BillingInterval | Unset): The recurrence a price is quoted for.
        prepaid_term_months (int | Unset): SEOUPFRONT: an SEO services package paid monthly (`1`, the default) or for
            its upfront term (`OrderConfig.prepaid_terms`, 3 months today) at the upfront price. Only on an SEO services
            `hosting_plan` line on the monthly interval, and only a term the package offers: anything else is a `422`
            (`refusal.cart.prepaidTermNotOffered`). The term is fixed at purchase.
        region (str | Unset): The data centre this hosting is bought for — carried onto the resulting subscription and
            used as the default region for sites created against it. Blank or omitted means no preference, and the customer
            chooses per site as before.

            Only meaningful on a `hosting_plan` line; sent on any other kind it is ignored rather than stored, because a
            region nothing will ever read is worse carried than dropped.

            ⛔ Refused with a `422` when it is not a data centre we can currently host in — the same set the create-site
            picker offers (`listHostingRegions`). A region we run with no capacity today carries error code
            `REGION_UNAVAILABLE`; a string that is not one of our regions stays `UNPROCESSABLE_ENTITY`. Accepting one we
            cannot honour would charge the customer for a choice that is then silently ignored on every site they create.

            ⚠️ A **preference, not a guarantee.** It is captured at purchase and read possibly months later; if by then no
            box in that region can take the site, the site is placed normally and the preference is ignored rather than the
            create being refused.
        compute (ComputeLineConfig | Unset): How one machine on a `compute_server` cart line is built.

            The values are **not trusted from here**: the engine re-resolves the whole order against the live vendor before
            the line is priced, so a zone the provider does not have, a size it no longer offers, or a field it rejects is a
            422 at add-to-cart — while the customer can still fix it, and before any money moves. That ordering is the point
            of the schema: the same refusals used to be reachable only from inside fulfilment, i.e. after the card had been
            captured.
        database (DatabaseLineConfig | Unset): The managed database a `managed_database` cart line buys.

            The values are **not trusted from here**: the engine re-resolves the whole purchase through the same validator
            fulfilment will use, so a size that is not on sale, a version we do not run, an engine/size mismatch, a name the
            organisation already uses or an account out of good standing is a `422` at add-to-cart — while the customer can
            still fix it, and before any money moves.

            `label` and `size` are required for a new database.: a line with `read_copy_of` buys a READ COPY of that
            existing PostgreSQL or highly available MySQL database instead; it is priced at the copied database's own plan,
            takes its label and size from it, and is refused with a `422` for a single-node MySQL, Valkey, a database that
            is not available yet, or one already at the read-copy limit.
    """

    kind: SellableLineKind
    domain_name: str | Unset = UNSET
    tld: str | Unset = UNSET
    period_years: int | Unset = UNSET
    held_line_id: None | Unset | UUID = UNSET
    domain_id: None | Unset | UUID = UNSET
    confirm_mail_loss: bool | Unset = UNSET
    nameservers: list[str] | Unset = UNSET
    privacy: bool | Unset = True
    auto_renew: bool | Unset = True
    availability_token: str | Unset = UNSET
    auth_code: str | Unset = UNSET
    registrar_route: RegistrationRouteKey | Unset = UNSET
    plan_version_id: None | Unset | UUID = UNSET
    extra_code: str | Unset = UNSET
    aged_domain_id: None | Unset | UUID = UNSET
    aged_destination: CartLineCreateAgedDestination | Unset = UNSET
    listing_package_id: None | Unset | UUID = UNSET
    requirements: CartLineCreateRequirements | Unset = UNSET
    interval: BillingInterval | Unset = UNSET
    prepaid_term_months: int | Unset = UNSET
    region: str | Unset = UNSET
    compute: ComputeLineConfig | Unset = UNSET
    database: DatabaseLineConfig | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        domain_name = self.domain_name

        tld = self.tld

        period_years = self.period_years

        held_line_id: None | str | Unset
        if isinstance(self.held_line_id, Unset):
            held_line_id = UNSET
        elif isinstance(self.held_line_id, UUID):
            held_line_id = str(self.held_line_id)
        else:
            held_line_id = self.held_line_id

        domain_id: None | str | Unset
        if isinstance(self.domain_id, Unset):
            domain_id = UNSET
        elif isinstance(self.domain_id, UUID):
            domain_id = str(self.domain_id)
        else:
            domain_id = self.domain_id

        confirm_mail_loss = self.confirm_mail_loss

        nameservers: list[str] | Unset = UNSET
        if not isinstance(self.nameservers, Unset):
            nameservers = self.nameservers

        privacy = self.privacy

        auto_renew = self.auto_renew

        availability_token = self.availability_token

        auth_code = self.auth_code

        registrar_route: str | Unset = UNSET
        if not isinstance(self.registrar_route, Unset):
            registrar_route = self.registrar_route.value

        plan_version_id: None | str | Unset
        if isinstance(self.plan_version_id, Unset):
            plan_version_id = UNSET
        elif isinstance(self.plan_version_id, UUID):
            plan_version_id = str(self.plan_version_id)
        else:
            plan_version_id = self.plan_version_id

        extra_code = self.extra_code

        aged_domain_id: None | str | Unset
        if isinstance(self.aged_domain_id, Unset):
            aged_domain_id = UNSET
        elif isinstance(self.aged_domain_id, UUID):
            aged_domain_id = str(self.aged_domain_id)
        else:
            aged_domain_id = self.aged_domain_id

        aged_destination: dict[str, Any] | Unset = UNSET
        if not isinstance(self.aged_destination, Unset):
            aged_destination = self.aged_destination.to_dict()

        listing_package_id: None | str | Unset
        if isinstance(self.listing_package_id, Unset):
            listing_package_id = UNSET
        elif isinstance(self.listing_package_id, UUID):
            listing_package_id = str(self.listing_package_id)
        else:
            listing_package_id = self.listing_package_id

        requirements: dict[str, Any] | Unset = UNSET
        if not isinstance(self.requirements, Unset):
            requirements = self.requirements.to_dict()

        interval: str | Unset = UNSET
        if not isinstance(self.interval, Unset):
            interval = self.interval.value

        prepaid_term_months = self.prepaid_term_months

        region = self.region

        compute: dict[str, Any] | Unset = UNSET
        if not isinstance(self.compute, Unset):
            compute = self.compute.to_dict()

        database: dict[str, Any] | Unset = UNSET
        if not isinstance(self.database, Unset):
            database = self.database.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
            }
        )
        if domain_name is not UNSET:
            field_dict["domain_name"] = domain_name
        if tld is not UNSET:
            field_dict["tld"] = tld
        if period_years is not UNSET:
            field_dict["period_years"] = period_years
        if held_line_id is not UNSET:
            field_dict["held_line_id"] = held_line_id
        if domain_id is not UNSET:
            field_dict["domain_id"] = domain_id
        if confirm_mail_loss is not UNSET:
            field_dict["confirm_mail_loss"] = confirm_mail_loss
        if nameservers is not UNSET:
            field_dict["nameservers"] = nameservers
        if privacy is not UNSET:
            field_dict["privacy"] = privacy
        if auto_renew is not UNSET:
            field_dict["auto_renew"] = auto_renew
        if availability_token is not UNSET:
            field_dict["availability_token"] = availability_token
        if auth_code is not UNSET:
            field_dict["auth_code"] = auth_code
        if registrar_route is not UNSET:
            field_dict["registrar_route"] = registrar_route
        if plan_version_id is not UNSET:
            field_dict["plan_version_id"] = plan_version_id
        if extra_code is not UNSET:
            field_dict["extra_code"] = extra_code
        if aged_domain_id is not UNSET:
            field_dict["aged_domain_id"] = aged_domain_id
        if aged_destination is not UNSET:
            field_dict["aged_destination"] = aged_destination
        if listing_package_id is not UNSET:
            field_dict["listing_package_id"] = listing_package_id
        if requirements is not UNSET:
            field_dict["requirements"] = requirements
        if interval is not UNSET:
            field_dict["interval"] = interval
        if prepaid_term_months is not UNSET:
            field_dict["prepaid_term_months"] = prepaid_term_months
        if region is not UNSET:
            field_dict["region"] = region
        if compute is not UNSET:
            field_dict["compute"] = compute
        if database is not UNSET:
            field_dict["database"] = database

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.cart_line_create_aged_destination import CartLineCreateAgedDestination  # noqa: PLC0415
        from ..models.cart_line_create_requirements import CartLineCreateRequirements  # noqa: PLC0415
        from ..models.compute_line_config import ComputeLineConfig  # noqa: PLC0415
        from ..models.database_line_config import DatabaseLineConfig  # noqa: PLC0415

        d = dict(src_dict)
        kind = SellableLineKind(d.pop("kind"))

        domain_name = d.pop("domain_name", UNSET)

        tld = d.pop("tld", UNSET)

        period_years = d.pop("period_years", UNSET)

        def _parse_held_line_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                held_line_id_type_0 = UUID(data)

                return held_line_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        held_line_id = _parse_held_line_id(d.pop("held_line_id", UNSET))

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

        confirm_mail_loss = d.pop("confirm_mail_loss", UNSET)

        nameservers = cast(list[str], d.pop("nameservers", UNSET))

        privacy = d.pop("privacy", UNSET)

        auto_renew = d.pop("auto_renew", UNSET)

        availability_token = d.pop("availability_token", UNSET)

        auth_code = d.pop("auth_code", UNSET)

        _registrar_route = d.pop("registrar_route", UNSET)
        registrar_route: RegistrationRouteKey | Unset
        if isinstance(_registrar_route, Unset):
            registrar_route = UNSET
        else:
            registrar_route = RegistrationRouteKey(_registrar_route)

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

        extra_code = d.pop("extra_code", UNSET)

        def _parse_aged_domain_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                aged_domain_id_type_0 = UUID(data)

                return aged_domain_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        aged_domain_id = _parse_aged_domain_id(d.pop("aged_domain_id", UNSET))

        _aged_destination = d.pop("aged_destination", UNSET)
        aged_destination: CartLineCreateAgedDestination | Unset
        if isinstance(_aged_destination, Unset):
            aged_destination = UNSET
        else:
            aged_destination = CartLineCreateAgedDestination.from_dict(_aged_destination)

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

        _requirements = d.pop("requirements", UNSET)
        requirements: CartLineCreateRequirements | Unset
        if isinstance(_requirements, Unset):
            requirements = UNSET
        else:
            requirements = CartLineCreateRequirements.from_dict(_requirements)

        _interval = d.pop("interval", UNSET)
        interval: BillingInterval | Unset
        if isinstance(_interval, Unset):
            interval = UNSET
        else:
            interval = BillingInterval(_interval)

        prepaid_term_months = d.pop("prepaid_term_months", UNSET)

        region = d.pop("region", UNSET)

        _compute = d.pop("compute", UNSET)
        compute: ComputeLineConfig | Unset
        if isinstance(_compute, Unset):
            compute = UNSET
        else:
            compute = ComputeLineConfig.from_dict(_compute)

        _database = d.pop("database", UNSET)
        database: DatabaseLineConfig | Unset
        if isinstance(_database, Unset):
            database = UNSET
        else:
            database = DatabaseLineConfig.from_dict(_database)

        cart_line_create = cls(
            kind=kind,
            domain_name=domain_name,
            tld=tld,
            period_years=period_years,
            held_line_id=held_line_id,
            domain_id=domain_id,
            confirm_mail_loss=confirm_mail_loss,
            nameservers=nameservers,
            privacy=privacy,
            auto_renew=auto_renew,
            availability_token=availability_token,
            auth_code=auth_code,
            registrar_route=registrar_route,
            plan_version_id=plan_version_id,
            extra_code=extra_code,
            aged_domain_id=aged_domain_id,
            aged_destination=aged_destination,
            listing_package_id=listing_package_id,
            requirements=requirements,
            interval=interval,
            prepaid_term_months=prepaid_term_months,
            region=region,
            compute=compute,
            database=database,
        )

        cart_line_create.additional_properties = d
        return cart_line_create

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
