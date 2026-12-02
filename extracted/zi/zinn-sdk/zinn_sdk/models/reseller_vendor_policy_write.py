from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.reseller_vendor_policy_write_seo_data_mode import ResellerVendorPolicyWriteSeoDataMode
from ..types import UNSET, Unset

T = TypeVar("T", bound="ResellerVendorPolicyWrite")


@_attrs_define
class ResellerVendorPolicyWrite:
    """
    Attributes:
        seo_data_mode (ResellerVendorPolicyWriteSeoDataMode | Unset):
    """

    seo_data_mode: ResellerVendorPolicyWriteSeoDataMode | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        seo_data_mode: str | Unset = UNSET
        if not isinstance(self.seo_data_mode, Unset):
            seo_data_mode = self.seo_data_mode.value

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if seo_data_mode is not UNSET:
            field_dict["seo_data_mode"] = seo_data_mode

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _seo_data_mode = d.pop("seo_data_mode", UNSET)
        seo_data_mode: ResellerVendorPolicyWriteSeoDataMode | Unset
        if isinstance(_seo_data_mode, Unset):
            seo_data_mode = UNSET
        else:
            seo_data_mode = ResellerVendorPolicyWriteSeoDataMode(_seo_data_mode)

        reseller_vendor_policy_write = cls(
            seo_data_mode=seo_data_mode,
        )

        return reseller_vendor_policy_write
