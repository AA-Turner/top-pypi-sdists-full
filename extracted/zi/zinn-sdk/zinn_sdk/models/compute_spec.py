from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.compute_spec_kind import ComputeSpecKind
from ..models.compute_spec_licence import ComputeSpecLicence
from ..models.compute_spec_os_family import ComputeSpecOsFamily
from ..types import UNSET, Unset

T = TypeVar("T", bound="ComputeSpec")


@_attrs_define
class ComputeSpec:
    """One purchasable machine size. ⛔ **No price field, ever** — retail price is catalogue data the customer sees on the
    plan, the provider's own figure is cost, and a cost rendered beside a size is a margin leak.

        Attributes:
            id (str): The size's id, and what an order names. When the provider published no sizes, our own sold tiers fill
                the list and this id **is** a plan code. ⛔⛔ On a customer response this is an opaque `sz-…` id (SUPPLYCHK,
                owner: server suppliers are never shown to customers) — a supplier's machine code names the supplier. An order
                or resize may send it back as given; the engine maps it to the real size.
            label (str): The size's display name: on a customer response the Zinn® plan name that sells this size, else `""`
                — never the supplier's product name.
            cores (int | None): vCPU count, or null when not stated. ⛔ A null stays null: a size rendered as "0 cores" reads
                as a broken product where a blank reads as "not stated", which is what it is.
            ram_mb (int | None): Memory in mebibytes, or null when not stated.
            disk_gb (int | None): Disk in gibibytes, or null when not stated.
            bandwidth_gb (int | None): Included transfer in gibibytes, or null when not stated.
            architecture (str): `x86` or `arm` as the provider states it; `""` when it states none, which is a real answer
                for a provider with one architecture and must **not** read as "either".

                ⛔⛔ **An image picker MUST filter on this.** A provider publishing both families ships x86 and ARM images as
                separate `ComputeImage` entries with the **same name**, so a picker that ignores it offers every image on every
                size and is wrong half the time — and the provider says so with a `400` *after* the customer has paid.
            os_family (ComputeSpecOsFamily): `windows` for a size sold with a Windows Server licence included; `""` for any
                other. ⛔⛔ A picker MUST match it to `ComputeImage.os_family`: Windows images go on Windows sizes only and
                Windows sizes take Windows images only (the order is refused otherwise, before anything is charged).
            kind (ComputeSpecKind | Unset): What kind of machine the size is, read server-side from the real size (a client
                can no longer read it from the id, which is opaque). A resize keeps the kind.
            licence (ComputeSpecLicence | Unset): `windows` for a licence-included Windows size, else `""`, read server-side
                from the real size. A resize keeps the licence.
    """

    id: str
    label: str
    cores: int | None
    ram_mb: int | None
    disk_gb: int | None
    bandwidth_gb: int | None
    architecture: str
    os_family: ComputeSpecOsFamily
    kind: ComputeSpecKind | Unset = UNSET
    licence: ComputeSpecLicence | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        label = self.label

        cores: int | None
        cores = self.cores

        ram_mb: int | None
        ram_mb = self.ram_mb

        disk_gb: int | None
        disk_gb = self.disk_gb

        bandwidth_gb: int | None
        bandwidth_gb = self.bandwidth_gb

        architecture = self.architecture

        os_family = self.os_family.value

        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        licence: str | Unset = UNSET
        if not isinstance(self.licence, Unset):
            licence = self.licence.value

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "label": label,
                "cores": cores,
                "ram_mb": ram_mb,
                "disk_gb": disk_gb,
                "bandwidth_gb": bandwidth_gb,
                "architecture": architecture,
                "os_family": os_family,
            }
        )
        if kind is not UNSET:
            field_dict["kind"] = kind
        if licence is not UNSET:
            field_dict["licence"] = licence

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        label = d.pop("label")

        def _parse_cores(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        cores = _parse_cores(d.pop("cores"))

        def _parse_ram_mb(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        ram_mb = _parse_ram_mb(d.pop("ram_mb"))

        def _parse_disk_gb(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        disk_gb = _parse_disk_gb(d.pop("disk_gb"))

        def _parse_bandwidth_gb(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        bandwidth_gb = _parse_bandwidth_gb(d.pop("bandwidth_gb"))

        architecture = d.pop("architecture")

        os_family = ComputeSpecOsFamily(d.pop("os_family"))

        _kind = d.pop("kind", UNSET)
        kind: ComputeSpecKind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = ComputeSpecKind(_kind)

        _licence = d.pop("licence", UNSET)
        licence: ComputeSpecLicence | Unset
        if isinstance(_licence, Unset):
            licence = UNSET
        else:
            licence = ComputeSpecLicence(_licence)

        compute_spec = cls(
            id=id,
            label=label,
            cores=cores,
            ram_mb=ram_mb,
            disk_gb=disk_gb,
            bandwidth_gb=bandwidth_gb,
            architecture=architecture,
            os_family=os_family,
            kind=kind,
            licence=licence,
        )

        return compute_spec
