from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="EspVerifiedDomain")


@_attrs_define
class EspVerifiedDomain:
    """
    Attributes:
        name (str):
        status (str):
        region (str | Unset):
    """

    name: str
    status: str
    region: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        status = self.status

        region = self.region

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "name": name,
                "status": status,
            }
        )
        if region is not UNSET:
            field_dict["region"] = region

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        status = d.pop("status")

        region = d.pop("region", UNSET)

        esp_verified_domain = cls(
            name=name,
            status=status,
            region=region,
        )

        return esp_verified_domain
