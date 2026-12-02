from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.run_site_word_press_ability_body_input import RunSiteWordPressAbilityBodyInput


T = TypeVar("T", bound="RunSiteWordPressAbilityBody")


@_attrs_define
class RunSiteWordPressAbilityBody:
    """
    Attributes:
        ability (str):  Example: pbs/list-pages.
        input_ (RunSiteWordPressAbilityBodyInput | Unset): The ability's input, matching its input schema.
    """

    ability: str
    input_: RunSiteWordPressAbilityBodyInput | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        ability = self.ability

        input_: dict[str, Any] | Unset = UNSET
        if not isinstance(self.input_, Unset):
            input_ = self.input_.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "ability": ability,
            }
        )
        if input_ is not UNSET:
            field_dict["input"] = input_

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.run_site_word_press_ability_body_input import RunSiteWordPressAbilityBodyInput  # noqa: PLC0415

        d = dict(src_dict)
        ability = d.pop("ability")

        _input_ = d.pop("input", UNSET)
        input_: RunSiteWordPressAbilityBodyInput | Unset
        if isinstance(_input_, Unset):
            input_ = UNSET
        else:
            input_ = RunSiteWordPressAbilityBodyInput.from_dict(_input_)

        run_site_word_press_ability_body = cls(
            ability=ability,
            input_=input_,
        )

        return run_site_word_press_ability_body
