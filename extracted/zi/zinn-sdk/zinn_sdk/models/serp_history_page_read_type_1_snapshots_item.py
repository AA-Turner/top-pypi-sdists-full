from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.serp_history_page_read_type_1_snapshots_item_results_item import (
        SerpHistoryPageReadType1SnapshotsItemResultsItem,
    )


T = TypeVar("T", bound="SerpHistoryPageReadType1SnapshotsItem")


@_attrs_define
class SerpHistoryPageReadType1SnapshotsItem:
    """
    Attributes:
        taken_at (str):
        our_position (int | None): Null when the domain is not among the stored organic results.
        results (list[SerpHistoryPageReadType1SnapshotsItemResultsItem]): The organic top ten in page order.
    """

    taken_at: str
    our_position: int | None
    results: list[SerpHistoryPageReadType1SnapshotsItemResultsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        taken_at = self.taken_at

        our_position: int | None
        our_position = self.our_position

        results = []
        for results_item_data in self.results:
            results_item = results_item_data.to_dict()
            results.append(results_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "taken_at": taken_at,
                "our_position": our_position,
                "results": results,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.serp_history_page_read_type_1_snapshots_item_results_item import (
            SerpHistoryPageReadType1SnapshotsItemResultsItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        taken_at = d.pop("taken_at")

        def _parse_our_position(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        our_position = _parse_our_position(d.pop("our_position"))

        results = []
        _results = d.pop("results")
        for results_item_data in _results:
            results_item = SerpHistoryPageReadType1SnapshotsItemResultsItem.from_dict(results_item_data)

            results.append(results_item)

        serp_history_page_read_type_1_snapshots_item = cls(
            taken_at=taken_at,
            our_position=our_position,
            results=results,
        )

        serp_history_page_read_type_1_snapshots_item.additional_properties = d
        return serp_history_page_read_type_1_snapshots_item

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
