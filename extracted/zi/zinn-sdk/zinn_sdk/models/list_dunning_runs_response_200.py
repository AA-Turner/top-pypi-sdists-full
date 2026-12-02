from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.dunning_run import DunningRun


T = TypeVar("T", bound="ListDunningRunsResponse200")


@_attrs_define
class ListDunningRunsResponse200:
    """
    Attributes:
        data (list[DunningRun]):
        total (int):
        statuses (list[str]): Every status the filter accepts, for the screen's tabs.
    """

    data: list[DunningRun]
    total: int
    statuses: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        total = self.total

        statuses = self.statuses

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "total": total,
                "statuses": statuses,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.dunning_run import DunningRun  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = DunningRun.from_dict(data_item_data)

            data.append(data_item)

        total = d.pop("total")

        statuses = cast(list[str], d.pop("statuses"))

        list_dunning_runs_response_200 = cls(
            data=data,
            total=total,
            statuses=statuses,
        )

        list_dunning_runs_response_200.additional_properties = d
        return list_dunning_runs_response_200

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
