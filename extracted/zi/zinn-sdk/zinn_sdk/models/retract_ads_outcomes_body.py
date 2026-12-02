from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.retract_ads_outcomes_body_retractions_item import RetractAdsOutcomesBodyRetractionsItem


T = TypeVar("T", bound="RetractAdsOutcomesBody")


@_attrs_define
class RetractAdsOutcomesBody:
    """
    Attributes:
        retractions (list[RetractAdsOutcomesBodyRetractionsItem]):
    """

    retractions: list[RetractAdsOutcomesBodyRetractionsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        retractions = []
        for retractions_item_data in self.retractions:
            retractions_item = retractions_item_data.to_dict()
            retractions.append(retractions_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "retractions": retractions,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.retract_ads_outcomes_body_retractions_item import RetractAdsOutcomesBodyRetractionsItem  # noqa: PLC0415

        d = dict(src_dict)
        retractions = []
        _retractions = d.pop("retractions")
        for retractions_item_data in _retractions:
            retractions_item = RetractAdsOutcomesBodyRetractionsItem.from_dict(retractions_item_data)

            retractions.append(retractions_item)

        retract_ads_outcomes_body = cls(
            retractions=retractions,
        )

        retract_ads_outcomes_body.additional_properties = d
        return retract_ads_outcomes_body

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
