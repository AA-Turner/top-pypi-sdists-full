from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.board_automation_action_params import BoardAutomationActionParams


T = TypeVar("T", bound="BoardAutomationAction")


@_attrs_define
class BoardAutomationAction:
    """
    Attributes:
        action (str):
        params (BoardAutomationActionParams | Unset): Validated against the catalogue; an unknown key is refused by
            name.
    """

    action: str
    params: BoardAutomationActionParams | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        action = self.action

        params: dict[str, Any] | Unset = UNSET
        if not isinstance(self.params, Unset):
            params = self.params.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "action": action,
            }
        )
        if params is not UNSET:
            field_dict["params"] = params

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.board_automation_action_params import BoardAutomationActionParams  # noqa: PLC0415

        d = dict(src_dict)
        action = d.pop("action")

        _params = d.pop("params", UNSET)
        params: BoardAutomationActionParams | Unset
        if isinstance(_params, Unset):
            params = UNSET
        else:
            params = BoardAutomationActionParams.from_dict(_params)

        board_automation_action = cls(
            action=action,
            params=params,
        )

        board_automation_action.additional_properties = d
        return board_automation_action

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
