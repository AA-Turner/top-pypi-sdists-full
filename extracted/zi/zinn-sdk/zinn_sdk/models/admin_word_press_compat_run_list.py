from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_word_press_compat_run import AdminWordPressCompatRun


T = TypeVar("T", bound="AdminWordPressCompatRunList")


@_attrs_define
class AdminWordPressCompatRunList:
    """
    Attributes:
        data (list[AdminWordPressCompatRun]):
        armed (bool): Whether the watch is testing: a pass in the last 90 minutes, on the worker that runs it, held the
            CI credential it dispatches with. `false` for no pass, a stale pass, or a pass with no credential. Reported by
            that worker, never by the pod answering this request, which holds no credential.
        max_in_flight (int): How many releases are tested at once. A concurrency bound, never a work bound.
    """

    data: list[AdminWordPressCompatRun]
    armed: bool
    max_in_flight: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        armed = self.armed

        max_in_flight = self.max_in_flight

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "armed": armed,
                "max_in_flight": max_in_flight,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_word_press_compat_run import AdminWordPressCompatRun  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = AdminWordPressCompatRun.from_dict(data_item_data)

            data.append(data_item)

        armed = d.pop("armed")

        max_in_flight = d.pop("max_in_flight")

        admin_word_press_compat_run_list = cls(
            data=data,
            armed=armed,
            max_in_flight=max_in_flight,
        )

        admin_word_press_compat_run_list.additional_properties = d
        return admin_word_press_compat_run_list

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
