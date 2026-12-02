from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.board_automation_context_field import BoardAutomationContextField


T = TypeVar("T", bound="BoardAutomationActionSpec")


@_attrs_define
class BoardAutomationActionSpec:
    """
    Attributes:
        key (str):
        needs_card (bool):
        external (bool): Whether the action reaches outside the engine.
        required (list[str]):
        params (list[BoardAutomationContextField]):
    """

    key: str
    needs_card: bool
    external: bool
    required: list[str]
    params: list[BoardAutomationContextField]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        needs_card = self.needs_card

        external = self.external

        required = self.required

        params = []
        for params_item_data in self.params:
            params_item = params_item_data.to_dict()
            params.append(params_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "needs_card": needs_card,
                "external": external,
                "required": required,
                "params": params,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.board_automation_context_field import BoardAutomationContextField  # noqa: PLC0415

        d = dict(src_dict)
        key = d.pop("key")

        needs_card = d.pop("needs_card")

        external = d.pop("external")

        required = cast(list[str], d.pop("required"))

        params = []
        _params = d.pop("params")
        for params_item_data in _params:
            params_item = BoardAutomationContextField.from_dict(params_item_data)

            params.append(params_item)

        board_automation_action_spec = cls(
            key=key,
            needs_card=needs_card,
            external=external,
            required=required,
            params=params,
        )

        board_automation_action_spec.additional_properties = d
        return board_automation_action_spec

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
