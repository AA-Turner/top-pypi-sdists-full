from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.admin_offer import AdminOffer


T = TypeVar("T", bound="AdminOfferList")


@_attrs_define
class AdminOfferList:
    """
    Attributes:
        data (list[AdminOffer]):
        signals (list[str]): Every signal name an operator may choose, read from the engine registry that decides
            eligibility rather than transcribed into the console. The admin picker renders exactly this list, so a newly
            registered signal is offerable with no frontend change. ⛔ It was a hand-written array in the screen until
            2026-09-06, and it was missing all six `no_extra_<category>` signals — the family `PREDICATES` generates with a
            comprehension — so a staff member could not build an offer against any of them (D21127).
    """

    data: list[AdminOffer]
    signals: list[str]

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        signals = self.signals

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "data": data,
                "signals": signals,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_offer import AdminOffer  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = AdminOffer.from_dict(data_item_data)

            data.append(data_item)

        signals = cast(list[str], d.pop("signals"))

        admin_offer_list = cls(
            data=data,
            signals=signals,
        )

        return admin_offer_list
