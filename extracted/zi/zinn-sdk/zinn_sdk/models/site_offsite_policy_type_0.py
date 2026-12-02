from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.offsite_destination import OffsiteDestination


T = TypeVar("T", bound="SiteOffsitePolicyType0")


@_attrs_define
class SiteOffsitePolicyType0:
    """
    Attributes:
        destination (OffsiteDestination): A place the customer lets us send backups to. Carries no credential, ever.
        retention_days (int):
        enabled (bool):
        copy_from (datetime.datetime):
    """

    destination: OffsiteDestination
    retention_days: int
    enabled: bool
    copy_from: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        destination = self.destination.to_dict()

        retention_days = self.retention_days

        enabled = self.enabled

        copy_from = self.copy_from.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "destination": destination,
                "retention_days": retention_days,
                "enabled": enabled,
                "copy_from": copy_from,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.offsite_destination import OffsiteDestination  # noqa: PLC0415

        d = dict(src_dict)
        destination = OffsiteDestination.from_dict(d.pop("destination"))

        retention_days = d.pop("retention_days")

        enabled = d.pop("enabled")

        copy_from = datetime.datetime.fromisoformat(d.pop("copy_from"))

        site_offsite_policy_type_0 = cls(
            destination=destination,
            retention_days=retention_days,
            enabled=enabled,
            copy_from=copy_from,
        )

        site_offsite_policy_type_0.additional_properties = d
        return site_offsite_policy_type_0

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
