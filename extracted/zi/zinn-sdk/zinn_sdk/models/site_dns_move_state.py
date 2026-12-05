from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.site_dns_move import SiteDnsMove
    from ..models.site_dns_move_choice import SiteDnsMoveChoice


T = TypeVar("T", bound="SiteDnsMoveState")


@_attrs_define
class SiteDnsMoveState:
    """
    Attributes:
        current_vendor (str):  Example: desec.
        own_dns (bool): The zone is in the customer's own connected DNS account.
        choices (list[SiteDnsMoveChoice]):
        move (None | SiteDnsMove):
    """

    current_vendor: str
    own_dns: bool
    choices: list[SiteDnsMoveChoice]
    move: None | SiteDnsMove
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.site_dns_move import SiteDnsMove  # noqa: PLC0415

        current_vendor = self.current_vendor

        own_dns = self.own_dns

        choices = []
        for choices_item_data in self.choices:
            choices_item = choices_item_data.to_dict()
            choices.append(choices_item)

        move: dict[str, Any] | None
        if isinstance(self.move, SiteDnsMove):
            move = self.move.to_dict()
        else:
            move = self.move

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "current_vendor": current_vendor,
                "own_dns": own_dns,
                "choices": choices,
                "move": move,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_dns_move import SiteDnsMove  # noqa: PLC0415
        from ..models.site_dns_move_choice import SiteDnsMoveChoice  # noqa: PLC0415

        d = dict(src_dict)
        current_vendor = d.pop("current_vendor")

        own_dns = d.pop("own_dns")

        choices = []
        _choices = d.pop("choices")
        for choices_item_data in _choices:
            choices_item = SiteDnsMoveChoice.from_dict(choices_item_data)

            choices.append(choices_item)

        def _parse_move(data: object) -> None | SiteDnsMove:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                move_type_0 = SiteDnsMove.from_dict(data)

                return move_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteDnsMove, data)

        move = _parse_move(d.pop("move"))

        site_dns_move_state = cls(
            current_vendor=current_vendor,
            own_dns=own_dns,
            choices=choices,
            move=move,
        )

        site_dns_move_state.additional_properties = d
        return site_dns_move_state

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
