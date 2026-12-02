from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_analytics_impact_changes_by_kind_item import AdsAnalyticsImpactChangesByKindItem


T = TypeVar("T", bound="AdsAnalyticsImpactChanges")


@_attrs_define
class AdsAnalyticsImpactChanges:
    """
    Attributes:
        total (int):
        undoable (int):
        by_kind (list[AdsAnalyticsImpactChangesByKindItem]):
    """

    total: int
    undoable: int
    by_kind: list[AdsAnalyticsImpactChangesByKindItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        total = self.total

        undoable = self.undoable

        by_kind = []
        for by_kind_item_data in self.by_kind:
            by_kind_item = by_kind_item_data.to_dict()
            by_kind.append(by_kind_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "total": total,
                "undoable": undoable,
                "by_kind": by_kind,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_analytics_impact_changes_by_kind_item import AdsAnalyticsImpactChangesByKindItem  # noqa: PLC0415

        d = dict(src_dict)
        total = d.pop("total")

        undoable = d.pop("undoable")

        by_kind = []
        _by_kind = d.pop("by_kind")
        for by_kind_item_data in _by_kind:
            by_kind_item = AdsAnalyticsImpactChangesByKindItem.from_dict(by_kind_item_data)

            by_kind.append(by_kind_item)

        ads_analytics_impact_changes = cls(
            total=total,
            undoable=undoable,
            by_kind=by_kind,
        )

        ads_analytics_impact_changes.additional_properties = d
        return ads_analytics_impact_changes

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
