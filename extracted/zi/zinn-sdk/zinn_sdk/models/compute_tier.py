from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.compute_tier_alternative_type_0 import ComputeTierAlternativeType0
    from ..models.compute_tier_bandwidth_tb_by_zone_item import ComputeTierBandwidthTbByZoneItem
    from ..models.compute_tier_cart_prices_item import ComputeTierCartPricesItem
    from ..models.compute_tier_price import ComputeTierPrice
    from ..models.compute_tier_setup_fee_by_zone_item import ComputeTierSetupFeeByZoneItem
    from ..models.compute_tier_zone_specs_item import ComputeTierZoneSpecsItem
    from ..models.compute_zone_price import ComputeZonePrice
    from ..models.compute_zone_setup_fee import ComputeZoneSetupFee


T = TypeVar("T", bound="ComputeTier")


@_attrs_define
class ComputeTier:
    """One tier we sell, published beside the provider's own sizes.

    Attributes:
        plan_code (str): The tier's plan code in our catalogue.
        vendor_spec (str): ⛔⛔ On a customer response the opaque `sz-…` alias of the provider's token for this size
            (SUPPLYCHK — suppliers are never shown to customers; staff see the token), or empty when our catalogue names
            none. A client joins a chosen size to its price on THIS field first, falling back to `plan_code` — the ids in
            `ComputeProvider.specs` are vendor tokens whenever `spec_source` is `vendor` and plan codes whenever it is
            `catalogue`, and both states occur. Joining on `plan_code` alone made every Zinn® Cloud size unbuyable when the
            vendor began publishing its spec list. An empty value must never match an empty spec id.
        name (str): The tier's name as the catalogue publishes it.
        deploy_target (str): Which compute range the tier belongs to.
        cores (int | None): vCPU count, or null when the plan does not state one.
        ram_gb (int | None): Memory in gibibytes, or null when the plan does not state one.
        disk_gb (int | None): Disk in gibibytes, or null when the plan does not state one.
        bandwidth_tb (int | None): Included transfer in tebibytes, or null when the plan does not state one.
        orderable (bool): False when neither the plan nor the provider names a machine size for this tier — the honest
            "not yet", so a screen can explain instead of offering a button that `422`s.
        price_minor (int | None): **Our** sell price for this tier, in minor units, per month. `null` when the catalogue
            names no price at that cadence — render that as "not available", never as free.

            ⛔ This is not the vendor's cost figure, which never reaches a customer: a `ComputeSpec` deliberately carries no
            price for exactly that reason. This is the price we publish, editable in admin, and a configurator that cannot
            show it sends the customer to a checkout to discover what they will pay.
        currency (str): ISO 4217 currency code (money is minor units + this code). Example: USD.
        prices (list[ComputeTierPrice]): Every billing cadence this size can be **bought** at, with the figure for each,
            in the order a term picker should render them.

            ⛔ **Build a term picker from this and from nothing else.** Offering "yearly" for a tier absent from this list is
            the defect the field exists to prevent: the choice looks live, `POST /v1/carts/{cartId}/lines` answers `422`,
            and — because a cart re-prices on every read — the basket then cannot be displayed at all until it is emptied.
            `price_minor` above is the headline monthly figure derived from this same list, so the two cannot disagree.

            The `interval` value here is exactly what the client sends back as `CartLineCreate.interval`, so the customer's
            choice reaches the cart verbatim rather than through a mapping either side could get wrong.
        zone_prices (list[ComputeZonePrice]): Every data centre this size is sold in, with the figure for each cadence.

            ⛔⛔ **When this is non-empty it is the ONLY charge basis, and `price_minor` above becomes a "from" figure.**
            Collect the data centre before quoting: the engine refuses an order that names none, because "pick the first
            one" is picking a price on the customer's behalf out of whatever order the provider happened to list its
            locations in.

            ⛔ It is also the **availability** list. Not every size exists in every data centre — the ARM sizes are European
            only — and a size absent from a zone here is one the provider refuses *after* the customer has paid.
        zoned (bool): Whether this size is priced per data centre, i.e. whether `price_minor` is a "from" figure and a
            zone must be chosen before anything can be quoted.

            ⛔ Published rather than derived from `zone_prices` being non-empty, for the same reason `ComputeServer.operable`
            is published: a client that computes its own answer will eventually compute a different one, and this one
            decides whether the word "from" appears next to a price.
        bandwidth_tb_by_zone (list[ComputeTierBandwidthTbByZoneItem]): ⚖️ Q342 (2026-10-08): the traffic this size
            includes each month in each data centre, in decimal TB (10^12 bytes). gap 13: this is the CUSTOMER's allowance
            (90 % of the network provider's included traffic for this machine type there), the line the machine is powered
            off at unless a traffic pack is added. Empty when the provider's rate card cannot be read (never a guess) and on
            a range not priced per data centre. `bandwidth_tb` is the plan's single legacy figure, not this.
        zone_specs (list[ComputeTierZoneSpecsItem]): Region price (2026-10-29): one plan can be built on a different
            machine in different data centres (Zinn® Cloud Grow is Arm in the EU and x86 elsewhere). The machine each in-
            stock data centre builds this plan on now, and the traffic that machine includes there per month (TB of 2^40
            bytes, the supplier's own published figure; `null` when unknown — never a guess). Empty when stock is unknown or
            the range is not priced per data centre.
        plan_version_id (str): The plan version the price was read from. A cart line names the `plan_code` and the
            engine re-pins the version itself; this lets a basket notice that the catalogue moved underneath it.
        sold_out (bool): True when no data centre can supply this plan right now. The plan is still listed so the
            customer sees it is sold out rather than gone; `orderable` is then false, and it reopens by itself the moment
            the supplier has stock again.
        sold_out_zones (list[str]): Availability is per region. The data centres (as in `zone_prices`) this plan is
            priced in but cannot be supplied in right now. A plan sold out in some regions stays orderable in the others
            (`zone_prices` lists only those); the order screen shows these as sold out. A region kept off sale by our margin
            floor is never listed: it is not offered at all. On a `sold_out` plan, every region it is sold out in.
        alternative (ComputeTierAlternativeType0 | None): On a sold-out plan, the closest plan a customer can order
            right now instead (same product line, GPU only for GPU, the same range first); null otherwise.
        product_line (str | Unset): The `ProductLine.code` this tier's plan belongs to. A machine paid for by a
            subscription resizes only within its plan's product line; a move across lines is a new purchase and is refused,
            so a resize picker offers only this line's plans.
        panel_zone_prices (list[ComputeZonePrice] | Unset): ⚖️ BUILD-CLOUD r299: what this size costs WITH the Zinn®
            panel in each data centre where that is not the `zone_prices` figure. A panel box there is built on a faster
            machine with the same cores and memory, sold at its own price (about $4 a month more). An order with the panel
            in one of these data centres is charged this figure; a bare order, and every data centre absent here, is charged
            `zone_prices`. Empty on every other size.
        cart_prices (list[ComputeTierCartPricesItem] | Unset): What a term cart in the requested `?currency=` charges
            for this size, per cadence, from the same price source the cart reads. Empty when no currency was requested, on
            a size priced per data centre (see `cart_zone_prices`), or when the cart has no price in that currency.
        cart_zone_prices (list[ComputeZonePrice] | Unset): What a term cart in the requested `?currency=` charges for
            this size in each data centre: `zone_prices` in that currency, from the helper the cart itself uses. Empty for
            USD, without a requested currency, or when there is no exchange rate for it. `zone_prices` stays in USD because
            the hourly rate is derived from it.
        cart_panel_zone_prices (list[ComputeZonePrice] | Unset): `panel_zone_prices` in the requested `?currency=`, as a
            term cart charges them.
        cart_setup_fee_by_zone (list[ComputeZoneSetupFee] | Unset): `setup_fee_by_zone` in the requested `?currency=`,
            as a term cart charges it. Empty for USD.
        setup_fee_by_zone (list[ComputeTierSetupFeeByZoneItem] | Unset): The one-off setup fee this size carries in each
            data centre, passed on at cost and added to the basket as its own `setup_fee` line, so the order review can
            state the real first payment. Listed only where there is a fee; empty on a range priced without one.
    """

    plan_code: str
    vendor_spec: str
    name: str
    deploy_target: str
    cores: int | None
    ram_gb: int | None
    disk_gb: int | None
    bandwidth_tb: int | None
    orderable: bool
    price_minor: int | None
    currency: str
    prices: list[ComputeTierPrice]
    zone_prices: list[ComputeZonePrice]
    zoned: bool
    bandwidth_tb_by_zone: list[ComputeTierBandwidthTbByZoneItem]
    zone_specs: list[ComputeTierZoneSpecsItem]
    plan_version_id: str
    sold_out: bool
    sold_out_zones: list[str]
    alternative: ComputeTierAlternativeType0 | None
    product_line: str | Unset = UNSET
    panel_zone_prices: list[ComputeZonePrice] | Unset = UNSET
    cart_prices: list[ComputeTierCartPricesItem] | Unset = UNSET
    cart_zone_prices: list[ComputeZonePrice] | Unset = UNSET
    cart_panel_zone_prices: list[ComputeZonePrice] | Unset = UNSET
    cart_setup_fee_by_zone: list[ComputeZoneSetupFee] | Unset = UNSET
    setup_fee_by_zone: list[ComputeTierSetupFeeByZoneItem] | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        from ..models.compute_tier_alternative_type_0 import ComputeTierAlternativeType0  # noqa: PLC0415

        plan_code = self.plan_code

        vendor_spec = self.vendor_spec

        name = self.name

        deploy_target = self.deploy_target

        cores: int | None
        cores = self.cores

        ram_gb: int | None
        ram_gb = self.ram_gb

        disk_gb: int | None
        disk_gb = self.disk_gb

        bandwidth_tb: int | None
        bandwidth_tb = self.bandwidth_tb

        orderable = self.orderable

        price_minor: int | None
        price_minor = self.price_minor

        currency = self.currency

        prices = []
        for prices_item_data in self.prices:
            prices_item = prices_item_data.to_dict()
            prices.append(prices_item)

        zone_prices = []
        for zone_prices_item_data in self.zone_prices:
            zone_prices_item = zone_prices_item_data.to_dict()
            zone_prices.append(zone_prices_item)

        zoned = self.zoned

        bandwidth_tb_by_zone = []
        for bandwidth_tb_by_zone_item_data in self.bandwidth_tb_by_zone:
            bandwidth_tb_by_zone_item = bandwidth_tb_by_zone_item_data.to_dict()
            bandwidth_tb_by_zone.append(bandwidth_tb_by_zone_item)

        zone_specs = []
        for zone_specs_item_data in self.zone_specs:
            zone_specs_item = zone_specs_item_data.to_dict()
            zone_specs.append(zone_specs_item)

        plan_version_id = self.plan_version_id

        sold_out = self.sold_out

        sold_out_zones = self.sold_out_zones

        alternative: dict[str, Any] | None
        if isinstance(self.alternative, ComputeTierAlternativeType0):
            alternative = self.alternative.to_dict()
        else:
            alternative = self.alternative

        product_line = self.product_line

        panel_zone_prices: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.panel_zone_prices, Unset):
            panel_zone_prices = []
            for panel_zone_prices_item_data in self.panel_zone_prices:
                panel_zone_prices_item = panel_zone_prices_item_data.to_dict()
                panel_zone_prices.append(panel_zone_prices_item)

        cart_prices: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.cart_prices, Unset):
            cart_prices = []
            for cart_prices_item_data in self.cart_prices:
                cart_prices_item = cart_prices_item_data.to_dict()
                cart_prices.append(cart_prices_item)

        cart_zone_prices: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.cart_zone_prices, Unset):
            cart_zone_prices = []
            for cart_zone_prices_item_data in self.cart_zone_prices:
                cart_zone_prices_item = cart_zone_prices_item_data.to_dict()
                cart_zone_prices.append(cart_zone_prices_item)

        cart_panel_zone_prices: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.cart_panel_zone_prices, Unset):
            cart_panel_zone_prices = []
            for cart_panel_zone_prices_item_data in self.cart_panel_zone_prices:
                cart_panel_zone_prices_item = cart_panel_zone_prices_item_data.to_dict()
                cart_panel_zone_prices.append(cart_panel_zone_prices_item)

        cart_setup_fee_by_zone: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.cart_setup_fee_by_zone, Unset):
            cart_setup_fee_by_zone = []
            for cart_setup_fee_by_zone_item_data in self.cart_setup_fee_by_zone:
                cart_setup_fee_by_zone_item = cart_setup_fee_by_zone_item_data.to_dict()
                cart_setup_fee_by_zone.append(cart_setup_fee_by_zone_item)

        setup_fee_by_zone: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.setup_fee_by_zone, Unset):
            setup_fee_by_zone = []
            for setup_fee_by_zone_item_data in self.setup_fee_by_zone:
                setup_fee_by_zone_item = setup_fee_by_zone_item_data.to_dict()
                setup_fee_by_zone.append(setup_fee_by_zone_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "plan_code": plan_code,
                "vendor_spec": vendor_spec,
                "name": name,
                "deploy_target": deploy_target,
                "cores": cores,
                "ram_gb": ram_gb,
                "disk_gb": disk_gb,
                "bandwidth_tb": bandwidth_tb,
                "orderable": orderable,
                "price_minor": price_minor,
                "currency": currency,
                "prices": prices,
                "zone_prices": zone_prices,
                "zoned": zoned,
                "bandwidth_tb_by_zone": bandwidth_tb_by_zone,
                "zone_specs": zone_specs,
                "plan_version_id": plan_version_id,
                "sold_out": sold_out,
                "sold_out_zones": sold_out_zones,
                "alternative": alternative,
            }
        )
        if product_line is not UNSET:
            field_dict["product_line"] = product_line
        if panel_zone_prices is not UNSET:
            field_dict["panel_zone_prices"] = panel_zone_prices
        if cart_prices is not UNSET:
            field_dict["cart_prices"] = cart_prices
        if cart_zone_prices is not UNSET:
            field_dict["cart_zone_prices"] = cart_zone_prices
        if cart_panel_zone_prices is not UNSET:
            field_dict["cart_panel_zone_prices"] = cart_panel_zone_prices
        if cart_setup_fee_by_zone is not UNSET:
            field_dict["cart_setup_fee_by_zone"] = cart_setup_fee_by_zone
        if setup_fee_by_zone is not UNSET:
            field_dict["setup_fee_by_zone"] = setup_fee_by_zone

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_tier_alternative_type_0 import ComputeTierAlternativeType0  # noqa: PLC0415
        from ..models.compute_tier_bandwidth_tb_by_zone_item import ComputeTierBandwidthTbByZoneItem  # noqa: PLC0415
        from ..models.compute_tier_cart_prices_item import ComputeTierCartPricesItem  # noqa: PLC0415
        from ..models.compute_tier_price import ComputeTierPrice  # noqa: PLC0415
        from ..models.compute_tier_setup_fee_by_zone_item import ComputeTierSetupFeeByZoneItem  # noqa: PLC0415
        from ..models.compute_tier_zone_specs_item import ComputeTierZoneSpecsItem  # noqa: PLC0415
        from ..models.compute_zone_price import ComputeZonePrice  # noqa: PLC0415
        from ..models.compute_zone_setup_fee import ComputeZoneSetupFee  # noqa: PLC0415

        d = dict(src_dict)
        plan_code = d.pop("plan_code")

        vendor_spec = d.pop("vendor_spec")

        name = d.pop("name")

        deploy_target = d.pop("deploy_target")

        def _parse_cores(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        cores = _parse_cores(d.pop("cores"))

        def _parse_ram_gb(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        ram_gb = _parse_ram_gb(d.pop("ram_gb"))

        def _parse_disk_gb(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        disk_gb = _parse_disk_gb(d.pop("disk_gb"))

        def _parse_bandwidth_tb(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        bandwidth_tb = _parse_bandwidth_tb(d.pop("bandwidth_tb"))

        orderable = d.pop("orderable")

        def _parse_price_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        price_minor = _parse_price_minor(d.pop("price_minor"))

        currency = d.pop("currency")

        prices = []
        _prices = d.pop("prices")
        for prices_item_data in _prices:
            prices_item = ComputeTierPrice.from_dict(prices_item_data)

            prices.append(prices_item)

        zone_prices = []
        _zone_prices = d.pop("zone_prices")
        for zone_prices_item_data in _zone_prices:
            zone_prices_item = ComputeZonePrice.from_dict(zone_prices_item_data)

            zone_prices.append(zone_prices_item)

        zoned = d.pop("zoned")

        bandwidth_tb_by_zone = []
        _bandwidth_tb_by_zone = d.pop("bandwidth_tb_by_zone")
        for bandwidth_tb_by_zone_item_data in _bandwidth_tb_by_zone:
            bandwidth_tb_by_zone_item = ComputeTierBandwidthTbByZoneItem.from_dict(bandwidth_tb_by_zone_item_data)

            bandwidth_tb_by_zone.append(bandwidth_tb_by_zone_item)

        zone_specs = []
        _zone_specs = d.pop("zone_specs")
        for zone_specs_item_data in _zone_specs:
            zone_specs_item = ComputeTierZoneSpecsItem.from_dict(zone_specs_item_data)

            zone_specs.append(zone_specs_item)

        plan_version_id = d.pop("plan_version_id")

        sold_out = d.pop("sold_out")

        sold_out_zones = cast(list[str], d.pop("sold_out_zones"))

        def _parse_alternative(data: object) -> ComputeTierAlternativeType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                alternative_type_0 = ComputeTierAlternativeType0.from_dict(data)

                return alternative_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ComputeTierAlternativeType0 | None, data)

        alternative = _parse_alternative(d.pop("alternative"))

        product_line = d.pop("product_line", UNSET)

        _panel_zone_prices = d.pop("panel_zone_prices", UNSET)
        panel_zone_prices: list[ComputeZonePrice] | Unset = UNSET
        if _panel_zone_prices is not UNSET:
            panel_zone_prices = []
            for panel_zone_prices_item_data in _panel_zone_prices:
                panel_zone_prices_item = ComputeZonePrice.from_dict(panel_zone_prices_item_data)

                panel_zone_prices.append(panel_zone_prices_item)

        _cart_prices = d.pop("cart_prices", UNSET)
        cart_prices: list[ComputeTierCartPricesItem] | Unset = UNSET
        if _cart_prices is not UNSET:
            cart_prices = []
            for cart_prices_item_data in _cart_prices:
                cart_prices_item = ComputeTierCartPricesItem.from_dict(cart_prices_item_data)

                cart_prices.append(cart_prices_item)

        _cart_zone_prices = d.pop("cart_zone_prices", UNSET)
        cart_zone_prices: list[ComputeZonePrice] | Unset = UNSET
        if _cart_zone_prices is not UNSET:
            cart_zone_prices = []
            for cart_zone_prices_item_data in _cart_zone_prices:
                cart_zone_prices_item = ComputeZonePrice.from_dict(cart_zone_prices_item_data)

                cart_zone_prices.append(cart_zone_prices_item)

        _cart_panel_zone_prices = d.pop("cart_panel_zone_prices", UNSET)
        cart_panel_zone_prices: list[ComputeZonePrice] | Unset = UNSET
        if _cart_panel_zone_prices is not UNSET:
            cart_panel_zone_prices = []
            for cart_panel_zone_prices_item_data in _cart_panel_zone_prices:
                cart_panel_zone_prices_item = ComputeZonePrice.from_dict(cart_panel_zone_prices_item_data)

                cart_panel_zone_prices.append(cart_panel_zone_prices_item)

        _cart_setup_fee_by_zone = d.pop("cart_setup_fee_by_zone", UNSET)
        cart_setup_fee_by_zone: list[ComputeZoneSetupFee] | Unset = UNSET
        if _cart_setup_fee_by_zone is not UNSET:
            cart_setup_fee_by_zone = []
            for cart_setup_fee_by_zone_item_data in _cart_setup_fee_by_zone:
                cart_setup_fee_by_zone_item = ComputeZoneSetupFee.from_dict(cart_setup_fee_by_zone_item_data)

                cart_setup_fee_by_zone.append(cart_setup_fee_by_zone_item)

        _setup_fee_by_zone = d.pop("setup_fee_by_zone", UNSET)
        setup_fee_by_zone: list[ComputeTierSetupFeeByZoneItem] | Unset = UNSET
        if _setup_fee_by_zone is not UNSET:
            setup_fee_by_zone = []
            for setup_fee_by_zone_item_data in _setup_fee_by_zone:
                setup_fee_by_zone_item = ComputeTierSetupFeeByZoneItem.from_dict(setup_fee_by_zone_item_data)

                setup_fee_by_zone.append(setup_fee_by_zone_item)

        compute_tier = cls(
            plan_code=plan_code,
            vendor_spec=vendor_spec,
            name=name,
            deploy_target=deploy_target,
            cores=cores,
            ram_gb=ram_gb,
            disk_gb=disk_gb,
            bandwidth_tb=bandwidth_tb,
            orderable=orderable,
            price_minor=price_minor,
            currency=currency,
            prices=prices,
            zone_prices=zone_prices,
            zoned=zoned,
            bandwidth_tb_by_zone=bandwidth_tb_by_zone,
            zone_specs=zone_specs,
            plan_version_id=plan_version_id,
            sold_out=sold_out,
            sold_out_zones=sold_out_zones,
            alternative=alternative,
            product_line=product_line,
            panel_zone_prices=panel_zone_prices,
            cart_prices=cart_prices,
            cart_zone_prices=cart_zone_prices,
            cart_panel_zone_prices=cart_panel_zone_prices,
            cart_setup_fee_by_zone=cart_setup_fee_by_zone,
            setup_fee_by_zone=setup_fee_by_zone,
        )

        return compute_tier
