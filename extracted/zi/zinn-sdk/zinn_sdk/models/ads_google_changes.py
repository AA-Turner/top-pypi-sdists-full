from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_google_change import AdsGoogleChange
    from ..models.ads_google_changes_auto_apply import AdsGoogleChangesAutoApply
    from ..models.ads_google_changes_counts import AdsGoogleChangesCounts


T = TypeVar("T", bound="AdsGoogleChanges")


@_attrs_define
class AdsGoogleChanges:
    """
    Attributes:
        items (list[AdsGoogleChange]):
        counts (AdsGoogleChangesCounts): Rows per verdict.
        auto_apply (AdsGoogleChangesAutoApply):
    """

    items: list[AdsGoogleChange]
    counts: AdsGoogleChangesCounts
    auto_apply: AdsGoogleChangesAutoApply
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        counts = self.counts.to_dict()

        auto_apply = self.auto_apply.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "items": items,
                "counts": counts,
                "auto_apply": auto_apply,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_google_change import AdsGoogleChange  # noqa: PLC0415
        from ..models.ads_google_changes_auto_apply import AdsGoogleChangesAutoApply  # noqa: PLC0415
        from ..models.ads_google_changes_counts import AdsGoogleChangesCounts  # noqa: PLC0415

        d = dict(src_dict)
        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = AdsGoogleChange.from_dict(items_item_data)

            items.append(items_item)

        counts = AdsGoogleChangesCounts.from_dict(d.pop("counts"))

        auto_apply = AdsGoogleChangesAutoApply.from_dict(d.pop("auto_apply"))

        ads_google_changes = cls(
            items=items,
            counts=counts,
            auto_apply=auto_apply,
        )

        ads_google_changes.additional_properties = d
        return ads_google_changes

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
