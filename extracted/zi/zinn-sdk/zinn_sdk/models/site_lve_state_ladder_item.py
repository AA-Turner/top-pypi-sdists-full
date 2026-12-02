from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteLveStateLadderItem")


@_attrs_define
class SiteLveStateLadderItem:
    """
    Attributes:
        key (str):
        label_key (str):
        current (bool):
        speed (int):
        pmem_mb (int):
        ep (int):
        nproc (int):
        io_kbps (int):
        iops (int):
        inodes (int):
    """

    key: str
    label_key: str
    current: bool
    speed: int
    pmem_mb: int
    ep: int
    nproc: int
    io_kbps: int
    iops: int
    inodes: int

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        label_key = self.label_key

        current = self.current

        speed = self.speed

        pmem_mb = self.pmem_mb

        ep = self.ep

        nproc = self.nproc

        io_kbps = self.io_kbps

        iops = self.iops

        inodes = self.inodes

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "key": key,
                "label_key": label_key,
                "current": current,
                "speed": speed,
                "pmem_mb": pmem_mb,
                "ep": ep,
                "nproc": nproc,
                "io_kbps": io_kbps,
                "iops": iops,
                "inodes": inodes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key")

        label_key = d.pop("label_key")

        current = d.pop("current")

        speed = d.pop("speed")

        pmem_mb = d.pop("pmem_mb")

        ep = d.pop("ep")

        nproc = d.pop("nproc")

        io_kbps = d.pop("io_kbps")

        iops = d.pop("iops")

        inodes = d.pop("inodes")

        site_lve_state_ladder_item = cls(
            key=key,
            label_key=label_key,
            current=current,
            speed=speed,
            pmem_mb=pmem_mb,
            ep=ep,
            nproc=nproc,
            io_kbps=io_kbps,
            iops=iops,
            inodes=inodes,
        )

        return site_lve_state_ladder_item
