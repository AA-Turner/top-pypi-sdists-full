from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.compute_vps_quote_interval import ComputeVpsQuoteInterval

T = TypeVar("T", bound="ComputeVpsQuote")


@_attrs_define
class ComputeVpsQuote:
    """One configured VPS, itemised. Every figure is integer minor units of `currency`; `total_minor` is the sum and is the
    number to show the customer.

        Attributes:
            currency (str):
            interval (ComputeVpsQuoteInterval):
            machine_minor (int): The machine itself, from its **plan** — never from the add-on catalogue.
            image_minor (int):
            cpanel_minor (int):
            backup_minor (int):
            disk_minor (int):
            total_minor (int):
    """

    currency: str
    interval: ComputeVpsQuoteInterval
    machine_minor: int
    image_minor: int
    cpanel_minor: int
    backup_minor: int
    disk_minor: int
    total_minor: int

    def to_dict(self) -> dict[str, Any]:
        currency = self.currency

        interval = self.interval.value

        machine_minor = self.machine_minor

        image_minor = self.image_minor

        cpanel_minor = self.cpanel_minor

        backup_minor = self.backup_minor

        disk_minor = self.disk_minor

        total_minor = self.total_minor

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "currency": currency,
                "interval": interval,
                "machine_minor": machine_minor,
                "image_minor": image_minor,
                "cpanel_minor": cpanel_minor,
                "backup_minor": backup_minor,
                "disk_minor": disk_minor,
                "total_minor": total_minor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        currency = d.pop("currency")

        interval = ComputeVpsQuoteInterval(d.pop("interval"))

        machine_minor = d.pop("machine_minor")

        image_minor = d.pop("image_minor")

        cpanel_minor = d.pop("cpanel_minor")

        backup_minor = d.pop("backup_minor")

        disk_minor = d.pop("disk_minor")

        total_minor = d.pop("total_minor")

        compute_vps_quote = cls(
            currency=currency,
            interval=interval,
            machine_minor=machine_minor,
            image_minor=image_minor,
            cpanel_minor=cpanel_minor,
            backup_minor=backup_minor,
            disk_minor=disk_minor,
            total_minor=total_minor,
        )

        return compute_vps_quote
