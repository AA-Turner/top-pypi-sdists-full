from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="ResellerClientVendorWrite")


@_attrs_define
class ResellerClientVendorWrite:
    """
    Attributes:
        daily_lookup_cap (int | None | Unset): Daily research lookups for this client. `null` removes your cap. Can only
            reduce what their plan grants.
        billed_data_enabled (bool | Unset):
    """

    daily_lookup_cap: int | None | Unset = UNSET
    billed_data_enabled: bool | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        daily_lookup_cap: int | None | Unset
        if isinstance(self.daily_lookup_cap, Unset):
            daily_lookup_cap = UNSET
        else:
            daily_lookup_cap = self.daily_lookup_cap

        billed_data_enabled = self.billed_data_enabled

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if daily_lookup_cap is not UNSET:
            field_dict["daily_lookup_cap"] = daily_lookup_cap
        if billed_data_enabled is not UNSET:
            field_dict["billed_data_enabled"] = billed_data_enabled

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_daily_lookup_cap(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        daily_lookup_cap = _parse_daily_lookup_cap(d.pop("daily_lookup_cap", UNSET))

        billed_data_enabled = d.pop("billed_data_enabled", UNSET)

        reseller_client_vendor_write = cls(
            daily_lookup_cap=daily_lookup_cap,
            billed_data_enabled=billed_data_enabled,
        )

        return reseller_client_vendor_write
