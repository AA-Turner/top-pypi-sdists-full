from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.event_mode_window_offer_code import EventModeWindowOfferCode

if TYPE_CHECKING:
    from ..models.exam_boost_money import ExamBoostMoney


T = TypeVar("T", bound="EventModeWindowOffer")


@_attrs_define
class EventModeWindowOffer:
    """One sellable event mode window and its price (`null` when not offered).

    Attributes:
        code (EventModeWindowOfferCode):
        hours (int):
        price (ExamBoostMoney | None):
    """

    code: EventModeWindowOfferCode
    hours: int
    price: ExamBoostMoney | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.exam_boost_money import ExamBoostMoney  # noqa: PLC0415

        code = self.code.value

        hours = self.hours

        price: dict[str, Any] | None
        if isinstance(self.price, ExamBoostMoney):
            price = self.price.to_dict()
        else:
            price = self.price

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "hours": hours,
                "price": price,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.exam_boost_money import ExamBoostMoney  # noqa: PLC0415

        d = dict(src_dict)
        code = EventModeWindowOfferCode(d.pop("code"))

        hours = d.pop("hours")

        def _parse_price(data: object) -> ExamBoostMoney | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                price_type_1 = ExamBoostMoney.from_dict(data)

                return price_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ExamBoostMoney | None, data)

        price = _parse_price(d.pop("price"))

        event_mode_window_offer = cls(
            code=code,
            hours=hours,
            price=price,
        )

        event_mode_window_offer.additional_properties = d
        return event_mode_window_offer

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
