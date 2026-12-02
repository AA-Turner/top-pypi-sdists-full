from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="FleetHostProvisionCreate")


@_attrs_define
class FleetHostProvisionCreate:
    """Declare a NEW worker host. ⛔ `pool` and `capacity` are required and have no defaults: `Worker.serves_pool` matches
    EXACTLY, so a box with the wrong (or a blank) pool costs money monthly and can never receive a customer, and a box
    at capacity 0 is invisible to placement while looking healthy on every tile.

        Attributes:
            hostname (str): The box's stable, deliberate name. Also its Vault path (`secret/worker-host/<hostname>`) and its
                Terraform key. Example: zinn-worker-pbn-dev-2.
            pool (str): Placement pool. `pbn` serves the Footprint-Free line, `mainstream-basic` the mainstream line.
                Example: pbn.
            capacity (int): How many sites this box accepts. 0 means "not yet sized" and keeps it out of placement. Example:
                10.
            region (str | Unset):  Example: nbg1.
            server_type (str | Unset): The box size, e.g. `cx33`. Optional — blank keeps the previous behaviour exactly
                (Terraform's own default, which carries the `cx23` refusal from D1181).

                When given it is checked against `engine/engine/platform/worker_sizes.json` AND against Hetzner's live stock for
                `region`: the architecture/RAM floor (CloudLinux, LiteSpeed and Imunify360 are x86-only, so an ARM SKU of the
                same size and price would provision clean and never converge), the measured denial set, and whether that
                location can supply the type **right now**. The last one is the important one: a size that is priced but out of
                stock fails at `terraform apply`, after the request is accepted and a licence seat consumed, and the operator
                then learns only that the box never heartbeated six hours later (D18200).

                `GET /v1/admin/fleet/worker-sizes` is the list to choose from. Example: cx33.
            driver (str | Unset): The HostingWorkerDriver adapter this box speaks. Blank falls back to the org's default
                hosting connection. Example: cloudlinux.
            web_server (str | Unset):  Example: litespeed.
            product_lines (list[str] | Unset): Product-line codes this box serves. Empty means every line.
    """

    hostname: str
    pool: str
    capacity: int
    region: str | Unset = UNSET
    server_type: str | Unset = UNSET
    driver: str | Unset = UNSET
    web_server: str | Unset = UNSET
    product_lines: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        hostname = self.hostname

        pool = self.pool

        capacity = self.capacity

        region = self.region

        server_type = self.server_type

        driver = self.driver

        web_server = self.web_server

        product_lines: list[str] | Unset = UNSET
        if not isinstance(self.product_lines, Unset):
            product_lines = self.product_lines

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "hostname": hostname,
                "pool": pool,
                "capacity": capacity,
            }
        )
        if region is not UNSET:
            field_dict["region"] = region
        if server_type is not UNSET:
            field_dict["server_type"] = server_type
        if driver is not UNSET:
            field_dict["driver"] = driver
        if web_server is not UNSET:
            field_dict["web_server"] = web_server
        if product_lines is not UNSET:
            field_dict["product_lines"] = product_lines

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        hostname = d.pop("hostname")

        pool = d.pop("pool")

        capacity = d.pop("capacity")

        region = d.pop("region", UNSET)

        server_type = d.pop("server_type", UNSET)

        driver = d.pop("driver", UNSET)

        web_server = d.pop("web_server", UNSET)

        product_lines = cast(list[str], d.pop("product_lines", UNSET))

        fleet_host_provision_create = cls(
            hostname=hostname,
            pool=pool,
            capacity=capacity,
            region=region,
            server_type=server_type,
            driver=driver,
            web_server=web_server,
            product_lines=product_lines,
        )

        fleet_host_provision_create.additional_properties = d
        return fleet_host_provision_create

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
