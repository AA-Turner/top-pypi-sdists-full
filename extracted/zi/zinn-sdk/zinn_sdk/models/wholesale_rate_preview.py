from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.wholesale_rate_impact import WholesaleRateImpact


T = TypeVar("T", bound="WholesaleRatePreview")


@_attrs_define
class WholesaleRatePreview:
    """
    Attributes:
        data (list[WholesaleRateImpact]):
        affected_programs (int): Distinct resellers who would be notified. Never a count of all resellers.
        increases (int): Of those, how many would pay more.
        notice_error (str): Empty when the date is allowed. Otherwise the reason the save would be refused — reported
            here rather than raised, so the operator can see the consequence of the date they picked.
    """

    data: list[WholesaleRateImpact]
    affected_programs: int
    increases: int
    notice_error: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        affected_programs = self.affected_programs

        increases = self.increases

        notice_error = self.notice_error

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "affected_programs": affected_programs,
                "increases": increases,
                "notice_error": notice_error,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.wholesale_rate_impact import WholesaleRateImpact  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = WholesaleRateImpact.from_dict(data_item_data)

            data.append(data_item)

        affected_programs = d.pop("affected_programs")

        increases = d.pop("increases")

        notice_error = d.pop("notice_error")

        wholesale_rate_preview = cls(
            data=data,
            affected_programs=affected_programs,
            increases=increases,
            notice_error=notice_error,
        )

        wholesale_rate_preview.additional_properties = d
        return wholesale_rate_preview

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
