from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_tracking_check_diagnoses_item_code import AdsTrackingCheckDiagnosesItemCode

if TYPE_CHECKING:
    from ..models.ads_tracking_check_diagnoses_item_figures import AdsTrackingCheckDiagnosesItemFigures


T = TypeVar("T", bound="AdsTrackingCheckDiagnosesItem")


@_attrs_define
class AdsTrackingCheckDiagnosesItem:
    """
    Attributes:
        code (AdsTrackingCheckDiagnosesItemCode):
        figures (AdsTrackingCheckDiagnosesItemFigures):
    """

    code: AdsTrackingCheckDiagnosesItemCode
    figures: AdsTrackingCheckDiagnosesItemFigures
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code.value

        figures = self.figures.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "figures": figures,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_tracking_check_diagnoses_item_figures import AdsTrackingCheckDiagnosesItemFigures  # noqa: PLC0415

        d = dict(src_dict)
        code = AdsTrackingCheckDiagnosesItemCode(d.pop("code"))

        figures = AdsTrackingCheckDiagnosesItemFigures.from_dict(d.pop("figures"))

        ads_tracking_check_diagnoses_item = cls(
            code=code,
            figures=figures,
        )

        ads_tracking_check_diagnoses_item.additional_properties = d
        return ads_tracking_check_diagnoses_item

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
