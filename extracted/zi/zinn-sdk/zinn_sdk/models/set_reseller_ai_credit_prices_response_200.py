from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.reseller_ai_pack import ResellerAiPack


T = TypeVar("T", bound="SetResellerAiCreditPricesResponse200")


@_attrs_define
class SetResellerAiCreditPricesResponse200:
    """
    Attributes:
        packs (list[ResellerAiPack]):
    """

    packs: list[ResellerAiPack]

    def to_dict(self) -> dict[str, Any]:
        packs = []
        for packs_item_data in self.packs:
            packs_item = packs_item_data.to_dict()
            packs.append(packs_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "packs": packs,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.reseller_ai_pack import ResellerAiPack  # noqa: PLC0415

        d = dict(src_dict)
        packs = []
        _packs = d.pop("packs")
        for packs_item_data in _packs:
            packs_item = ResellerAiPack.from_dict(packs_item_data)

            packs.append(packs_item)

        set_reseller_ai_credit_prices_response_200 = cls(
            packs=packs,
        )

        return set_reseller_ai_credit_prices_response_200
