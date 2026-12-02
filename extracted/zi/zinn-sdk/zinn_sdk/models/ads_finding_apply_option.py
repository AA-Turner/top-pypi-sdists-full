from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_finding_apply_option_option import AdsFindingApplyOptionOption
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsFindingApplyOption")


@_attrs_define
class AdsFindingApplyOption:
    """BUDGETMV1 (za-186) — which option of a budget-move proposal to apply.

    Attributes:
        option (AdsFindingApplyOptionOption | Unset):  Default: AdsFindingApplyOptionOption.MOVE.
    """

    option: AdsFindingApplyOptionOption | Unset = AdsFindingApplyOptionOption.MOVE
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        option: str | Unset = UNSET
        if not isinstance(self.option, Unset):
            option = self.option.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if option is not UNSET:
            field_dict["option"] = option

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _option = d.pop("option", UNSET)
        option: AdsFindingApplyOptionOption | Unset
        if isinstance(_option, Unset):
            option = UNSET
        else:
            option = AdsFindingApplyOptionOption(_option)

        ads_finding_apply_option = cls(
            option=option,
        )

        ads_finding_apply_option.additional_properties = d
        return ads_finding_apply_option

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
