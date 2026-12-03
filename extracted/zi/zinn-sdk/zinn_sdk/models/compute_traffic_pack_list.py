from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.compute_traffic_auto_top_up import ComputeTrafficAutoTopUp
    from ..models.compute_traffic_pack import ComputeTrafficPack
    from ..models.compute_traffic_status import ComputeTrafficStatus


T = TypeVar("T", bound="ComputeTrafficPackList")


@_attrs_define
class ComputeTrafficPackList:
    """
    Attributes:
        data (list[ComputeTrafficPack]):
        status (ComputeTrafficStatus):
        auto_top_up (ComputeTrafficAutoTopUp): section 4 (owner Q6). Opt-in auto top-up from Zinn® credit ONLY, never a
            card: `tb` TB are bought when the server is forecast to run out within 24 hours, at most `max_packs_per_period`
            times a month. Off by default.
        expiry_note (str):
    """

    data: list[ComputeTrafficPack]
    status: ComputeTrafficStatus
    auto_top_up: ComputeTrafficAutoTopUp
    expiry_note: str

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        status = self.status.to_dict()

        auto_top_up = self.auto_top_up.to_dict()

        expiry_note = self.expiry_note

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "data": data,
                "status": status,
                "auto_top_up": auto_top_up,
                "expiry_note": expiry_note,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_traffic_auto_top_up import ComputeTrafficAutoTopUp  # noqa: PLC0415
        from ..models.compute_traffic_pack import ComputeTrafficPack  # noqa: PLC0415
        from ..models.compute_traffic_status import ComputeTrafficStatus  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = ComputeTrafficPack.from_dict(data_item_data)

            data.append(data_item)

        status = ComputeTrafficStatus.from_dict(d.pop("status"))

        auto_top_up = ComputeTrafficAutoTopUp.from_dict(d.pop("auto_top_up"))

        expiry_note = d.pop("expiry_note")

        compute_traffic_pack_list = cls(
            data=data,
            status=status,
            auto_top_up=auto_top_up,
            expiry_note=expiry_note,
        )

        return compute_traffic_pack_list
