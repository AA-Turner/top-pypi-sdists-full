from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.board_automation_context_field import BoardAutomationContextField


T = TypeVar("T", bound="BoardAutomationTriggerSpec")


@_attrs_define
class BoardAutomationTriggerSpec:
    """
    Attributes:
        key (str):
        card_scoped (bool): When false, a card action cannot be paired with this trigger — refused at save time rather
            than failing silently on its first real firing.
        scheduled (bool):
        context_fields (list[BoardAutomationContextField]):
        config_fields (list[BoardAutomationContextField] | Unset):
    """

    key: str
    card_scoped: bool
    scheduled: bool
    context_fields: list[BoardAutomationContextField]
    config_fields: list[BoardAutomationContextField] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        card_scoped = self.card_scoped

        scheduled = self.scheduled

        context_fields = []
        for context_fields_item_data in self.context_fields:
            context_fields_item = context_fields_item_data.to_dict()
            context_fields.append(context_fields_item)

        config_fields: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.config_fields, Unset):
            config_fields = []
            for config_fields_item_data in self.config_fields:
                config_fields_item = config_fields_item_data.to_dict()
                config_fields.append(config_fields_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "card_scoped": card_scoped,
                "scheduled": scheduled,
                "context_fields": context_fields,
            }
        )
        if config_fields is not UNSET:
            field_dict["config_fields"] = config_fields

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.board_automation_context_field import BoardAutomationContextField  # noqa: PLC0415

        d = dict(src_dict)
        key = d.pop("key")

        card_scoped = d.pop("card_scoped")

        scheduled = d.pop("scheduled")

        context_fields = []
        _context_fields = d.pop("context_fields")
        for context_fields_item_data in _context_fields:
            context_fields_item = BoardAutomationContextField.from_dict(context_fields_item_data)

            context_fields.append(context_fields_item)

        _config_fields = d.pop("config_fields", UNSET)
        config_fields: list[BoardAutomationContextField] | Unset = UNSET
        if _config_fields is not UNSET:
            config_fields = []
            for config_fields_item_data in _config_fields:
                config_fields_item = BoardAutomationContextField.from_dict(config_fields_item_data)

                config_fields.append(config_fields_item)

        board_automation_trigger_spec = cls(
            key=key,
            card_scoped=card_scoped,
            scheduled=scheduled,
            context_fields=context_fields,
            config_fields=config_fields,
        )

        board_automation_trigger_spec.additional_properties = d
        return board_automation_trigger_spec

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
