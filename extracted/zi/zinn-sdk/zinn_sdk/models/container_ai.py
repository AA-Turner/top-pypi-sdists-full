from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.container_ai_paused_by_type_1 import ContainerAiPausedByType1
from ..models.container_ai_paused_by_type_2_type_1 import ContainerAiPausedByType2Type1
from ..models.container_ai_paused_by_type_3_type_1 import ContainerAiPausedByType3Type1

if TYPE_CHECKING:
    from ..models.container_ai_prices_item import ContainerAiPricesItem


T = TypeVar("T", bound="ContainerAi")


@_attrs_define
class ContainerAi:
    """
    Attributes:
        available (bool): Whether AI can be switched on for this app.
        enabled (bool):
        paused_by (ContainerAiPausedByType1 | ContainerAiPausedByType2Type1 | ContainerAiPausedByType3Type1 | None): Why
            AI is not answering although it is on.
        monthly_limit_minor (int): In cents of `currency`.
        currency (str):
        spent_micros (int): Charged this calendar month (UTC), in millionths of `currency`.
        answers (int):
        key_hint (str): The last four characters of the key.
        key_name (str):
        url_name (str):
        url (str):
        prices (list[ContainerAiPricesItem]): What AI costs, by model, in cents of `currency`. The price per token is
            charged; the price of short answers is an estimate. Empty where AI is not offered.
    """

    available: bool
    enabled: bool
    paused_by: ContainerAiPausedByType1 | ContainerAiPausedByType2Type1 | ContainerAiPausedByType3Type1 | None
    monthly_limit_minor: int
    currency: str
    spent_micros: int
    answers: int
    key_hint: str
    key_name: str
    url_name: str
    url: str
    prices: list[ContainerAiPricesItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        available = self.available

        enabled = self.enabled

        paused_by: None | str
        if isinstance(self.paused_by, ContainerAiPausedByType1):
            paused_by = self.paused_by.value
        elif isinstance(self.paused_by, ContainerAiPausedByType2Type1):
            paused_by = self.paused_by.value
        elif isinstance(self.paused_by, ContainerAiPausedByType3Type1):
            paused_by = self.paused_by.value
        else:
            paused_by = self.paused_by

        monthly_limit_minor = self.monthly_limit_minor

        currency = self.currency

        spent_micros = self.spent_micros

        answers = self.answers

        key_hint = self.key_hint

        key_name = self.key_name

        url_name = self.url_name

        url = self.url

        prices = []
        for prices_item_data in self.prices:
            prices_item = prices_item_data.to_dict()
            prices.append(prices_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "available": available,
                "enabled": enabled,
                "paused_by": paused_by,
                "monthly_limit_minor": monthly_limit_minor,
                "currency": currency,
                "spent_micros": spent_micros,
                "answers": answers,
                "key_hint": key_hint,
                "key_name": key_name,
                "url_name": url_name,
                "url": url,
                "prices": prices,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.container_ai_prices_item import ContainerAiPricesItem  # noqa: PLC0415

        d = dict(src_dict)
        available = d.pop("available")

        enabled = d.pop("enabled")

        def _parse_paused_by(
            data: object,
        ) -> ContainerAiPausedByType1 | ContainerAiPausedByType2Type1 | ContainerAiPausedByType3Type1 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                paused_by_type_1 = ContainerAiPausedByType1(data)

                return paused_by_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                paused_by_type_2_type_1 = ContainerAiPausedByType2Type1(data)

                return paused_by_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                paused_by_type_3_type_1 = ContainerAiPausedByType3Type1(data)

                return paused_by_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                ContainerAiPausedByType1 | ContainerAiPausedByType2Type1 | ContainerAiPausedByType3Type1 | None, data
            )

        paused_by = _parse_paused_by(d.pop("paused_by"))

        monthly_limit_minor = d.pop("monthly_limit_minor")

        currency = d.pop("currency")

        spent_micros = d.pop("spent_micros")

        answers = d.pop("answers")

        key_hint = d.pop("key_hint")

        key_name = d.pop("key_name")

        url_name = d.pop("url_name")

        url = d.pop("url")

        prices = []
        _prices = d.pop("prices")
        for prices_item_data in _prices:
            prices_item = ContainerAiPricesItem.from_dict(prices_item_data)

            prices.append(prices_item)

        container_ai = cls(
            available=available,
            enabled=enabled,
            paused_by=paused_by,
            monthly_limit_minor=monthly_limit_minor,
            currency=currency,
            spent_micros=spent_micros,
            answers=answers,
            key_hint=key_hint,
            key_name=key_name,
            url_name=url_name,
            url=url,
            prices=prices,
        )

        container_ai.additional_properties = d
        return container_ai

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
