from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="VendorAllowance")


@_attrs_define
class VendorAllowance:
    """The **effective** ceiling on one site service, after the vendor package's allowance and the quantity the customer
    actually bought have been reconciled: the lower of the two, with either side being unlimited yielding to the other.
    Distinct from `HostingAllowance`, which reports what the package advertises — this reports what the customer may
    use, and the two differ whenever a plan sells less than the package template happens to permit.

        Attributes:
            value (int | None): The effective ceiling, or null when `unlimited` is true. Example: 10.
            unlimited (bool): Whether neither the package nor the entitlement publishes a ceiling.
    """

    value: int | None
    unlimited: bool

    def to_dict(self) -> dict[str, Any]:
        value: int | None
        value = self.value

        unlimited = self.unlimited

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "value": value,
                "unlimited": unlimited,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_value(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        value = _parse_value(d.pop("value"))

        unlimited = d.pop("unlimited")

        vendor_allowance = cls(
            value=value,
            unlimited=unlimited,
        )

        return vendor_allowance
