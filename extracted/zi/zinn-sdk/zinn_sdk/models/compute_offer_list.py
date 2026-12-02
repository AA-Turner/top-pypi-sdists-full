from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.compute_offer import ComputeOffer


T = TypeVar("T", bound="ComputeOfferList")


@_attrs_define
class ComputeOfferList:
    """
    Attributes:
        data (list[ComputeOffer]):
        lock_seconds (int): How long a basket holds an offer's quoted figure.
    """

    data: list[ComputeOffer]
    lock_seconds: int

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        lock_seconds = self.lock_seconds

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "data": data,
                "lock_seconds": lock_seconds,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_offer import ComputeOffer  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = ComputeOffer.from_dict(data_item_data)

            data.append(data_item)

        lock_seconds = d.pop("lock_seconds")

        compute_offer_list = cls(
            data=data,
            lock_seconds=lock_seconds,
        )

        return compute_offer_list
