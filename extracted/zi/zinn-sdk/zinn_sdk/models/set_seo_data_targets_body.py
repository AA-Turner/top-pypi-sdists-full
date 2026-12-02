from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.set_seo_data_targets_body_competitors_item import SetSeoDataTargetsBodyCompetitorsItem


T = TypeVar("T", bound="SetSeoDataTargetsBody")


@_attrs_define
class SetSeoDataTargetsBody:
    """
    Attributes:
        competitors (list[SetSeoDataTargetsBodyCompetitorsItem]):
    """

    competitors: list[SetSeoDataTargetsBodyCompetitorsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        competitors = []
        for competitors_item_data in self.competitors:
            competitors_item = competitors_item_data.to_dict()
            competitors.append(competitors_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "competitors": competitors,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.set_seo_data_targets_body_competitors_item import SetSeoDataTargetsBodyCompetitorsItem  # noqa: PLC0415

        d = dict(src_dict)
        competitors = []
        _competitors = d.pop("competitors")
        for competitors_item_data in _competitors:
            competitors_item = SetSeoDataTargetsBodyCompetitorsItem.from_dict(competitors_item_data)

            competitors.append(competitors_item)

        set_seo_data_targets_body = cls(
            competitors=competitors,
        )

        set_seo_data_targets_body.additional_properties = d
        return set_seo_data_targets_body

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
