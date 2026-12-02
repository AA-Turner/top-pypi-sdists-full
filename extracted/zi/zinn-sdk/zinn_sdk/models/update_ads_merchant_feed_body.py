from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.update_ads_merchant_feed_body_mode import UpdateAdsMerchantFeedBodyMode
from ..types import UNSET, Unset

T = TypeVar("T", bound="UpdateAdsMerchantFeedBody")


@_attrs_define
class UpdateAdsMerchantFeedBody:
    """
    Attributes:
        mode (UpdateAdsMerchantFeedBodyMode | Unset):
        waste_threshold_micros (int | None | Unset):
        store_id (str | Unset):
    """

    mode: UpdateAdsMerchantFeedBodyMode | Unset = UNSET
    waste_threshold_micros: int | None | Unset = UNSET
    store_id: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        mode: str | Unset = UNSET
        if not isinstance(self.mode, Unset):
            mode = self.mode.value

        waste_threshold_micros: int | None | Unset
        if isinstance(self.waste_threshold_micros, Unset):
            waste_threshold_micros = UNSET
        else:
            waste_threshold_micros = self.waste_threshold_micros

        store_id = self.store_id

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if mode is not UNSET:
            field_dict["mode"] = mode
        if waste_threshold_micros is not UNSET:
            field_dict["waste_threshold_micros"] = waste_threshold_micros
        if store_id is not UNSET:
            field_dict["store_id"] = store_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _mode = d.pop("mode", UNSET)
        mode: UpdateAdsMerchantFeedBodyMode | Unset
        if isinstance(_mode, Unset):
            mode = UNSET
        else:
            mode = UpdateAdsMerchantFeedBodyMode(_mode)

        def _parse_waste_threshold_micros(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        waste_threshold_micros = _parse_waste_threshold_micros(d.pop("waste_threshold_micros", UNSET))

        store_id = d.pop("store_id", UNSET)

        update_ads_merchant_feed_body = cls(
            mode=mode,
            waste_threshold_micros=waste_threshold_micros,
            store_id=store_id,
        )

        return update_ads_merchant_feed_body
