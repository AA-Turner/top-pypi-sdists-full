from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="PublicOwnCloudIncluded")


@_attrs_define
class PublicOwnCloudIncluded:
    """The monthly traffic one size includes in one city; overage starts above it.

    Attributes:
        location (str): Our own city slug (`falkenstein`, `singapore`), never a supplier zone token.
        tb (float): Decimal terabytes (10^12 bytes) included per month, rounded down to 0.01 TB (gap 13).
    """

    location: str
    tb: float

    def to_dict(self) -> dict[str, Any]:
        location = self.location

        tb = self.tb

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "location": location,
                "tb": tb,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        location = d.pop("location")

        tb = d.pop("tb")

        public_own_cloud_included = cls(
            location=location,
            tb=tb,
        )

        return public_own_cloud_included
