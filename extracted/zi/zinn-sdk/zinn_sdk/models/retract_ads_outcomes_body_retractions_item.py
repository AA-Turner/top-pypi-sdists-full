from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.retract_ads_outcomes_body_retractions_item_kind import RetractAdsOutcomesBodyRetractionsItemKind

T = TypeVar("T", bound="RetractAdsOutcomesBodyRetractionsItem")


@_attrs_define
class RetractAdsOutcomesBodyRetractionsItem:
    """
    Attributes:
        kind (RetractAdsOutcomesBodyRetractionsItemKind):
        external_ref (str):
    """

    kind: RetractAdsOutcomesBodyRetractionsItemKind
    external_ref: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        external_ref = self.external_ref

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "external_ref": external_ref,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = RetractAdsOutcomesBodyRetractionsItemKind(d.pop("kind"))

        external_ref = d.pop("external_ref")

        retract_ads_outcomes_body_retractions_item = cls(
            kind=kind,
            external_ref=external_ref,
        )

        retract_ads_outcomes_body_retractions_item.additional_properties = d
        return retract_ads_outcomes_body_retractions_item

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
