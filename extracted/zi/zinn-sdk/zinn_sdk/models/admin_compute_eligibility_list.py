from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_compute_eligibility import AdminComputeEligibility


T = TypeVar("T", bound="AdminComputeEligibilityList")


@_attrs_define
class AdminComputeEligibilityList:
    """
    Attributes:
        data (list[AdminComputeEligibility]):
        states (list[str] | Unset): The selectable states, served rather than hardcoded in the console.
        next_cursor (None | str | Unset):
        has_more (bool | Unset):
    """

    data: list[AdminComputeEligibility]
    states: list[str] | Unset = UNSET
    next_cursor: None | str | Unset = UNSET
    has_more: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        states: list[str] | Unset = UNSET
        if not isinstance(self.states, Unset):
            states = self.states

        next_cursor: None | str | Unset
        if isinstance(self.next_cursor, Unset):
            next_cursor = UNSET
        else:
            next_cursor = self.next_cursor

        has_more = self.has_more

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
            }
        )
        if states is not UNSET:
            field_dict["states"] = states
        if next_cursor is not UNSET:
            field_dict["next_cursor"] = next_cursor
        if has_more is not UNSET:
            field_dict["has_more"] = has_more

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_compute_eligibility import AdminComputeEligibility  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = AdminComputeEligibility.from_dict(data_item_data)

            data.append(data_item)

        states = cast(list[str], d.pop("states", UNSET))

        def _parse_next_cursor(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        next_cursor = _parse_next_cursor(d.pop("next_cursor", UNSET))

        has_more = d.pop("has_more", UNSET)

        admin_compute_eligibility_list = cls(
            data=data,
            states=states,
            next_cursor=next_cursor,
            has_more=has_more,
        )

        admin_compute_eligibility_list.additional_properties = d
        return admin_compute_eligibility_list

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
