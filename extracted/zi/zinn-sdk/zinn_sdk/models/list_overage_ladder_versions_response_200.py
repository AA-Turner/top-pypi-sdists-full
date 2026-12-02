from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.list_overage_ladder_versions_response_200_ladder import ListOverageLadderVersionsResponse200Ladder
    from ..models.overage_ladder_version import OverageLadderVersion


T = TypeVar("T", bound="ListOverageLadderVersionsResponse200")


@_attrs_define
class ListOverageLadderVersionsResponse200:
    """
    Attributes:
        data (list[OverageLadderVersion]):
        total (int):
        ladder (ListOverageLadderVersionsResponse200Ladder):
    """

    data: list[OverageLadderVersion]
    total: int
    ladder: ListOverageLadderVersionsResponse200Ladder
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        total = self.total

        ladder = self.ladder.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "total": total,
                "ladder": ladder,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.list_overage_ladder_versions_response_200_ladder import ListOverageLadderVersionsResponse200Ladder  # noqa: PLC0415
        from ..models.overage_ladder_version import OverageLadderVersion  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = OverageLadderVersion.from_dict(data_item_data)

            data.append(data_item)

        total = d.pop("total")

        ladder = ListOverageLadderVersionsResponse200Ladder.from_dict(d.pop("ladder"))

        list_overage_ladder_versions_response_200 = cls(
            data=data,
            total=total,
            ladder=ladder,
        )

        list_overage_ladder_versions_response_200.additional_properties = d
        return list_overage_ladder_versions_response_200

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
