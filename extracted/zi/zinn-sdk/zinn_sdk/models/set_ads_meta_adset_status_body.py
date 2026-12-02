from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.set_ads_meta_adset_status_body_status import SetAdsMetaAdsetStatusBodyStatus

T = TypeVar("T", bound="SetAdsMetaAdsetStatusBody")


@_attrs_define
class SetAdsMetaAdsetStatusBody:
    """
    Attributes:
        status (SetAdsMetaAdsetStatusBodyStatus):
    """

    status: SetAdsMetaAdsetStatusBodyStatus

    def to_dict(self) -> dict[str, Any]:
        status = self.status.value

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "status": status,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        status = SetAdsMetaAdsetStatusBodyStatus(d.pop("status"))

        set_ads_meta_adset_status_body = cls(
            status=status,
        )

        return set_ads_meta_adset_status_body
