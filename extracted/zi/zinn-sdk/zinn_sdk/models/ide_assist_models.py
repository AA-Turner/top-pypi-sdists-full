from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ide_assist_model import IdeAssistModel


T = TypeVar("T", bound="IdeAssistModels")


@_attrs_define
class IdeAssistModels:
    """The editor's model picker, cheapest first.

    Attributes:
        models (list[IdeAssistModel]):
        refusal (str): Why `models` is empty, when it is. Empty otherwise. An empty list with no reason cannot be told
            apart from "we could not look", so the reason travels with it.
    """

    models: list[IdeAssistModel]
    refusal: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        models = []
        for models_item_data in self.models:
            models_item = models_item_data.to_dict()
            models.append(models_item)

        refusal = self.refusal

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "models": models,
                "refusal": refusal,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ide_assist_model import IdeAssistModel  # noqa: PLC0415

        d = dict(src_dict)
        models = []
        _models = d.pop("models")
        for models_item_data in _models:
            models_item = IdeAssistModel.from_dict(models_item_data)

            models.append(models_item)

        refusal = d.pop("refusal")

        ide_assist_models = cls(
            models=models,
            refusal=refusal,
        )

        ide_assist_models.additional_properties = d
        return ide_assist_models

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
