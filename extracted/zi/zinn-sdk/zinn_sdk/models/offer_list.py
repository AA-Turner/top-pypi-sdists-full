from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.offer import Offer


T = TypeVar("T", bound="OfferList")


@_attrs_define
class OfferList:
    """
    Attributes:
        data (list[Offer]):
        slots (int): How many to show at once. ⚖️ The owner's number (3, 2026-08-28), served in the payload rather than
            hardcoded in the SPA so changing it is a deploy of one service instead of a coordinated release of the engine
            and both consoles. Reported in **every** shape of response, including the empty one, so a client sizing its
            panel from it never reads `undefined`. Example: 3.
    """

    data: list[Offer]
    slots: int

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        slots = self.slots

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "data": data,
                "slots": slots,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.offer import Offer  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = Offer.from_dict(data_item_data)

            data.append(data_item)

        slots = d.pop("slots")

        offer_list = cls(
            data=data,
            slots=slots,
        )

        return offer_list
