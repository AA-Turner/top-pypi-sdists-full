from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.agency_board_ai_models_items_item import AgencyBoardAiModelsItemsItem


T = TypeVar("T", bound="AgencyBoardAiModels")


@_attrs_define
class AgencyBoardAiModels:
    """
    Attributes:
        items (list[AgencyBoardAiModelsItemsItem]):
        reason (str): Which constraint produced this list — including when it is empty, so an empty picker is
            distinguishable from one that failed to look.
        default_model (None | str | Unset):
        default_provider (None | str | Unset):
    """

    items: list[AgencyBoardAiModelsItemsItem]
    reason: str
    default_model: None | str | Unset = UNSET
    default_provider: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        reason = self.reason

        default_model: None | str | Unset
        if isinstance(self.default_model, Unset):
            default_model = UNSET
        else:
            default_model = self.default_model

        default_provider: None | str | Unset
        if isinstance(self.default_provider, Unset):
            default_provider = UNSET
        else:
            default_provider = self.default_provider

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "items": items,
                "reason": reason,
            }
        )
        if default_model is not UNSET:
            field_dict["default_model"] = default_model
        if default_provider is not UNSET:
            field_dict["default_provider"] = default_provider

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.agency_board_ai_models_items_item import AgencyBoardAiModelsItemsItem  # noqa: PLC0415

        d = dict(src_dict)
        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = AgencyBoardAiModelsItemsItem.from_dict(items_item_data)

            items.append(items_item)

        reason = d.pop("reason")

        def _parse_default_model(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        default_model = _parse_default_model(d.pop("default_model", UNSET))

        def _parse_default_provider(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        default_provider = _parse_default_provider(d.pop("default_provider", UNSET))

        agency_board_ai_models = cls(
            items=items,
            reason=reason,
            default_model=default_model,
            default_provider=default_provider,
        )

        agency_board_ai_models.additional_properties = d
        return agency_board_ai_models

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
