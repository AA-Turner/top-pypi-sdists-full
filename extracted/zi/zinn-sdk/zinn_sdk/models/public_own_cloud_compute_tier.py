from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.public_own_cloud_compute_price import PublicOwnCloudComputePrice
    from ..models.public_own_cloud_compute_tier_alternative_type_1 import PublicOwnCloudComputeTierAlternativeType1
    from ..models.public_own_cloud_included import PublicOwnCloudIncluded
    from ..models.public_own_cloud_overage import PublicOwnCloudOverage
    from ..models.public_own_cloud_setup_fee import PublicOwnCloudSetupFee


T = TypeVar("T", bound="PublicOwnCloudComputeTier")


@_attrs_define
class PublicOwnCloudComputeTier:
    """One **Zinn® Private Cloud** size — the range we source ourselves — as a logged-out visitor may read it.

    ⛔⛔ **Every figure on this object is a MINIMUM across data centres**, which is what makes `from_prices` a different
    field from `PublicComputeTier.prices` rather than the same one under another name. On this range a size has no
    single price, so there is no honest way to render one number without the word *from* beside it.

    ⛔ `plan_version_id` and `deploy_target` are deliberately absent, unlike the sibling schema. Both exist there to let
    an anonymous basket resolve a purchase; nothing on this range can be bought anonymously (verification precedes a
    first machine), so publishing them would imply a checkout that does not exist.

        Attributes:
            plan_code (str): The stable catalogue code for the size.
            name (str): The customer-facing size name, e.g. "Zinn® Private Cloud Standard 4".
            cores (int | None): vCPU cores, or `null` when the catalogue does not state it.
            ram_gb (float | None): Memory in GB, or `null` when unstated. A **number**, for the reason
                `PublicComputeTier.ram_gb` records: an `integer` here silently drops a fractional size to `null`.
            disk_gb (int | None): Disk in GB, or `null` when the catalogue does not state it.
            bandwidth_tb (int | None): Monthly bandwidth in TB, or `null` when the catalogue does not state it.
            from_prices (list[PublicOwnCloudComputePrice]): The **cheapest** figure this size is sold at, one entry per
                cadence. ⛔ Not "the price": the dearest data centre can cost over 50% more, so a client that renders one of
                these without the word *from* is publishing a figure most orders cannot be placed at. The cheapest LIST price
                over every city the size is offered in, EVEN WHEN that city is sold out now, so the figure does not move with
                supplier stock; checkout still sells only cities in stock.
            locations (list[str]): The cities this size is **priced** in, as our own slugs (`falkenstein`, `singapore`) —
                never a supplier zone token. ⛔ Priced is not the same as buildable: stock is settled live at order time, so a
                client must not present this as availability. A city we have no public words for is omitted rather than
                published as a vendor key.
            overage_per_tb (list[PublicOwnCloudOverage]): What one TB of traffic **beyond the included amount** costs in
                each city, in USD — twice the network provider's published rate, read from the bandwidth ladder the meter bills
                from, so the page and the invoice are one figure. A city the ladder does not price is absent, never `0`. Charged
                automatically at thresholds, never in advance.
            bandwidth_tb_by_location (list[PublicOwnCloudIncluded]): ⚖️ Q342 (2026-10-08): the traffic this size INCLUDES
                each month in each city, in decimal TB (10^12 bytes, the unit the meter counts and a 1 TB pack adds), rounded
                down to 0.01 TB: the CUSTOMER's allowance, 90 % of the network provider's own included-traffic figure for this
                machine type there (gap 13), the line the machine is powered off at unless a traffic pack is added (e.g. 19.79
                TB in Europe and 0.98 TB in Singapore for the same VPS size). Empty when the provider's rate card cannot be read
                — never a guessed figure. `bandwidth_tb` is the single legacy figure and is not the allowance per city.
            setup_fee_by_location (list[PublicOwnCloudSetupFee]): The one-off setup fee this size carries in each city, in
                USD minor units, charged once with the order and never part of `from_prices`. The same figure the basket adds as
                its own line. Only cities with a known fee are listed: an empty list means there is none or it could not be
                read, so a client must not print "no setup fee" from it.
            alternative (None | PublicOwnCloudComputeTierAlternativeType1): On a `sold_out` size, the plan a visitor can
                order now instead (same product line, GPU only for GPU, closest size, matched by the stock watch). `null` on a
                size that is on sale, or when nothing comparable is available.
            unmetered_bandwidth (bool | Unset): `True` when this size is a dedicated (bare-metal) server in every city it
                sells in — such a server includes UNLIMITED bandwidth and is never charged for traffic, so `bandwidth_tb` is
                `null` and `overage_per_tb` is empty. Decided by the same zone test the bandwidth meter uses to skip a dedicated
                box, so "unlimited" is published exactly where nothing is billed. Always `false` on a cloud size, which is
                metered.
            sold_out (bool | Unset): `true` only when the request asked `include_sold_out=true` and the stock watch holds
                this size sold out: its prices are real, but no data centre can build it now, so it is not orderable. Always
                `false` on the default list, which omits such sizes.
    """

    plan_code: str
    name: str
    cores: int | None
    ram_gb: float | None
    disk_gb: int | None
    bandwidth_tb: int | None
    from_prices: list[PublicOwnCloudComputePrice]
    locations: list[str]
    overage_per_tb: list[PublicOwnCloudOverage]
    bandwidth_tb_by_location: list[PublicOwnCloudIncluded]
    setup_fee_by_location: list[PublicOwnCloudSetupFee]
    alternative: None | PublicOwnCloudComputeTierAlternativeType1
    unmetered_bandwidth: bool | Unset = UNSET
    sold_out: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.public_own_cloud_compute_tier_alternative_type_1 import PublicOwnCloudComputeTierAlternativeType1  # noqa: PLC0415

        plan_code = self.plan_code

        name = self.name

        cores: int | None
        cores = self.cores

        ram_gb: float | None
        ram_gb = self.ram_gb

        disk_gb: int | None
        disk_gb = self.disk_gb

        bandwidth_tb: int | None
        bandwidth_tb = self.bandwidth_tb

        from_prices = []
        for from_prices_item_data in self.from_prices:
            from_prices_item = from_prices_item_data.to_dict()
            from_prices.append(from_prices_item)

        locations = self.locations

        overage_per_tb = []
        for overage_per_tb_item_data in self.overage_per_tb:
            overage_per_tb_item = overage_per_tb_item_data.to_dict()
            overage_per_tb.append(overage_per_tb_item)

        bandwidth_tb_by_location = []
        for bandwidth_tb_by_location_item_data in self.bandwidth_tb_by_location:
            bandwidth_tb_by_location_item = bandwidth_tb_by_location_item_data.to_dict()
            bandwidth_tb_by_location.append(bandwidth_tb_by_location_item)

        setup_fee_by_location = []
        for setup_fee_by_location_item_data in self.setup_fee_by_location:
            setup_fee_by_location_item = setup_fee_by_location_item_data.to_dict()
            setup_fee_by_location.append(setup_fee_by_location_item)

        alternative: dict[str, Any] | None
        if isinstance(self.alternative, PublicOwnCloudComputeTierAlternativeType1):
            alternative = self.alternative.to_dict()
        else:
            alternative = self.alternative

        unmetered_bandwidth = self.unmetered_bandwidth

        sold_out = self.sold_out

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "plan_code": plan_code,
                "name": name,
                "cores": cores,
                "ram_gb": ram_gb,
                "disk_gb": disk_gb,
                "bandwidth_tb": bandwidth_tb,
                "from_prices": from_prices,
                "locations": locations,
                "overage_per_tb": overage_per_tb,
                "bandwidth_tb_by_location": bandwidth_tb_by_location,
                "setup_fee_by_location": setup_fee_by_location,
                "alternative": alternative,
            }
        )
        if unmetered_bandwidth is not UNSET:
            field_dict["unmetered_bandwidth"] = unmetered_bandwidth
        if sold_out is not UNSET:
            field_dict["sold_out"] = sold_out

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.public_own_cloud_compute_price import PublicOwnCloudComputePrice  # noqa: PLC0415
        from ..models.public_own_cloud_compute_tier_alternative_type_1 import PublicOwnCloudComputeTierAlternativeType1  # noqa: PLC0415
        from ..models.public_own_cloud_included import PublicOwnCloudIncluded  # noqa: PLC0415
        from ..models.public_own_cloud_overage import PublicOwnCloudOverage  # noqa: PLC0415
        from ..models.public_own_cloud_setup_fee import PublicOwnCloudSetupFee  # noqa: PLC0415

        d = dict(src_dict)
        plan_code = d.pop("plan_code")

        name = d.pop("name")

        def _parse_cores(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        cores = _parse_cores(d.pop("cores"))

        def _parse_ram_gb(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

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

        from_prices = []
        _from_prices = d.pop("from_prices")
        for from_prices_item_data in _from_prices:
            from_prices_item = PublicOwnCloudComputePrice.from_dict(from_prices_item_data)

            from_prices.append(from_prices_item)

        locations = cast(list[str], d.pop("locations"))

        overage_per_tb = []
        _overage_per_tb = d.pop("overage_per_tb")
        for overage_per_tb_item_data in _overage_per_tb:
            overage_per_tb_item = PublicOwnCloudOverage.from_dict(overage_per_tb_item_data)

            overage_per_tb.append(overage_per_tb_item)

        bandwidth_tb_by_location = []
        _bandwidth_tb_by_location = d.pop("bandwidth_tb_by_location")
        for bandwidth_tb_by_location_item_data in _bandwidth_tb_by_location:
            bandwidth_tb_by_location_item = PublicOwnCloudIncluded.from_dict(bandwidth_tb_by_location_item_data)

            bandwidth_tb_by_location.append(bandwidth_tb_by_location_item)

        setup_fee_by_location = []
        _setup_fee_by_location = d.pop("setup_fee_by_location")
        for setup_fee_by_location_item_data in _setup_fee_by_location:
            setup_fee_by_location_item = PublicOwnCloudSetupFee.from_dict(setup_fee_by_location_item_data)

            setup_fee_by_location.append(setup_fee_by_location_item)

        def _parse_alternative(data: object) -> None | PublicOwnCloudComputeTierAlternativeType1:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                alternative_type_1 = PublicOwnCloudComputeTierAlternativeType1.from_dict(data)

                return alternative_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | PublicOwnCloudComputeTierAlternativeType1, data)

        alternative = _parse_alternative(d.pop("alternative"))

        unmetered_bandwidth = d.pop("unmetered_bandwidth", UNSET)

        sold_out = d.pop("sold_out", UNSET)

        public_own_cloud_compute_tier = cls(
            plan_code=plan_code,
            name=name,
            cores=cores,
            ram_gb=ram_gb,
            disk_gb=disk_gb,
            bandwidth_tb=bandwidth_tb,
            from_prices=from_prices,
            locations=locations,
            overage_per_tb=overage_per_tb,
            bandwidth_tb_by_location=bandwidth_tb_by_location,
            setup_fee_by_location=setup_fee_by_location,
            alternative=alternative,
            unmetered_bandwidth=unmetered_bandwidth,
            sold_out=sold_out,
        )

        public_own_cloud_compute_tier.additional_properties = d
        return public_own_cloud_compute_tier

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
