from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.container_ai_prices_item_level import ContainerAiPricesItemLevel

T = TypeVar("T", bound="ContainerAiPricesItem")


@_attrs_define
class ContainerAiPricesItem:
    """
    Attributes:
        level (ContainerAiPricesItemLevel): The `standard` model answers when your app names none.
        model (str): The name to send as `model`.
        input_minor (int): Per million tokens your app sends.
        output_minor (int): Per million tokens the model writes.
        answers (int): How many short answers `answers_minor` is for.
        answers_minor (int): About what that many short answers cost.
    """

    level: ContainerAiPricesItemLevel
    model: str
    input_minor: int
    output_minor: int
    answers: int
    answers_minor: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        level = self.level.value

        model = self.model

        input_minor = self.input_minor

        output_minor = self.output_minor

        answers = self.answers

        answers_minor = self.answers_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "level": level,
                "model": model,
                "input_minor": input_minor,
                "output_minor": output_minor,
                "answers": answers,
                "answers_minor": answers_minor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        level = ContainerAiPricesItemLevel(d.pop("level"))

        model = d.pop("model")

        input_minor = d.pop("input_minor")

        output_minor = d.pop("output_minor")

        answers = d.pop("answers")

        answers_minor = d.pop("answers_minor")

        container_ai_prices_item = cls(
            level=level,
            model=model,
            input_minor=input_minor,
            output_minor=output_minor,
            answers=answers,
            answers_minor=answers_minor,
        )

        container_ai_prices_item.additional_properties = d
        return container_ai_prices_item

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
