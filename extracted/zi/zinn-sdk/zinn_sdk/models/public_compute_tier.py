from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.public_compute_tier_price import PublicComputeTierPrice


T = TypeVar("T", bound="PublicComputeTier")


@_attrs_define
class PublicComputeTier:
    """One sellable machine size. **Every** cadence it is priced at travels with it, so a term picker can render both
    figures honestly without a network round trip on a radio button.

    ⛔ The vendor's own spec token is deliberately absent and must stay absent: it is the platform's identifier for the
    machine, the cart resolves it server-side from `plan_code`, and a vendor-side identifier rendered to a customer is a
    margin leak.

        Attributes:
            plan_code (str): The stable catalogue code — what `addPublicCartServer` takes.
            name (str): The customer-facing size name, e.g. "Zinn® Cloud Medium".
            deploy_target (str): The compute target that builds this size — `aws_cloud` or `gcp_cloud`, our own accounts
                (W43-45). The per-data-centre `own_cloud` range is listed by `listCatalogOwnCloudCompute`, never here.
            plan_version_id (UUID): The immutable plan VERSION this tier's prices were read from. Published for parity with
                `listCatalogPlans`; the public cart does not require it.
            prices (list[PublicComputeTierPrice]): Every cadence this size is priced at, monthly first. A cadence absent
                here has no price row and must not be offered — choosing it would pass the configurator and `422` at add-to-
                basket.
            cores (int | None): vCPU cores, or `null` when the catalogue does not state it. ⛔ Always **present** — this and
                the three below are declared unconditionally on the engine's serializer, so an unstated figure arrives as
                `null`, never as a missing key. A client renders "not stated"; it must never render `0`.
            ram_gb (float | None): Memory in GB, or `null` when the catalogue does not state it. ⛔ A **number**, not an
                integer: Google Cloud's Micro is 3.75 GB, and an `integer` here published it as `null` — so the size carried no
                memory line at all, and a spec renderer that drops absent segments showed cores, disk and bandwidth and nothing
                about RAM.
            disk_gb (int | None): Disk in GB, or `null` when the catalogue does not state it.
            bandwidth_tb (float | None): Monthly bandwidth in TB, or `null` when the catalogue does not state it. ⚖️ gap 13
                (TRAFFIC-PACKS r13): for an own-cloud size this is the CUSTOMER's allowance in decimal TB (10^12 bytes), the
                same figure as the largest city in `PublicOwnCloudComputeTier.bandwidth_tb_by_location` (e.g. 19.79), never the
                network provider's own figure; `null` for a size that is unmetered (dedicated) in every city or whose provider
                rate card cannot be read.
    """

    plan_code: str
    name: str
    deploy_target: str
    plan_version_id: UUID
    prices: list[PublicComputeTierPrice]
    cores: int | None
    ram_gb: float | None
    disk_gb: int | None
    bandwidth_tb: float | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        plan_code = self.plan_code

        name = self.name

        deploy_target = self.deploy_target

        plan_version_id = str(self.plan_version_id)

        prices = []
        for prices_item_data in self.prices:
            prices_item = prices_item_data.to_dict()
            prices.append(prices_item)

        cores: int | None
        cores = self.cores

        ram_gb: float | None
        ram_gb = self.ram_gb

        disk_gb: int | None
        disk_gb = self.disk_gb

        bandwidth_tb: float | None
        bandwidth_tb = self.bandwidth_tb

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "plan_code": plan_code,
                "name": name,
                "deploy_target": deploy_target,
                "plan_version_id": plan_version_id,
                "prices": prices,
                "cores": cores,
                "ram_gb": ram_gb,
                "disk_gb": disk_gb,
                "bandwidth_tb": bandwidth_tb,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.public_compute_tier_price import PublicComputeTierPrice  # noqa: PLC0415

        d = dict(src_dict)
        plan_code = d.pop("plan_code")

        name = d.pop("name")

        deploy_target = d.pop("deploy_target")

        plan_version_id = UUID(d.pop("plan_version_id"))

        prices = []
        _prices = d.pop("prices")
        for prices_item_data in _prices:
            prices_item = PublicComputeTierPrice.from_dict(prices_item_data)

            prices.append(prices_item)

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

        def _parse_bandwidth_tb(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        bandwidth_tb = _parse_bandwidth_tb(d.pop("bandwidth_tb"))

        public_compute_tier = cls(
            plan_code=plan_code,
            name=name,
            deploy_target=deploy_target,
            plan_version_id=plan_version_id,
            prices=prices,
            cores=cores,
            ram_gb=ram_gb,
            disk_gb=disk_gb,
            bandwidth_tb=bandwidth_tb,
        )

        public_compute_tier.additional_properties = d
        return public_compute_tier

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
