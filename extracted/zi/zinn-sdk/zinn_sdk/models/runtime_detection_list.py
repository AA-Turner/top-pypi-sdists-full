from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.runtime_detection import RuntimeDetection
    from ..models.runtime_detection_coverage import RuntimeDetectionCoverage
    from ..models.runtime_detection_list_page import RuntimeDetectionListPage


T = TypeVar("T", bound="RuntimeDetectionList")


@_attrs_define
class RuntimeDetectionList:
    """
    Attributes:
        data (list[RuntimeDetection]):
        coverage (RuntimeDetectionCoverage): How much of the fleet is actually being watched — the denominator the
            detection list cannot supply about itself. ⛔ Built from the fleet's component health, never derived from the
            detections: a box with no Falco emits none, so a figure computed from them would report perfect coverage
            precisely where there is none.
        page (RuntimeDetectionListPage):
    """

    data: list[RuntimeDetection]
    coverage: RuntimeDetectionCoverage
    page: RuntimeDetectionListPage
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        coverage = self.coverage.to_dict()

        page = self.page.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "coverage": coverage,
                "page": page,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.runtime_detection import RuntimeDetection  # noqa: PLC0415
        from ..models.runtime_detection_coverage import RuntimeDetectionCoverage  # noqa: PLC0415
        from ..models.runtime_detection_list_page import RuntimeDetectionListPage  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = RuntimeDetection.from_dict(data_item_data)

            data.append(data_item)

        coverage = RuntimeDetectionCoverage.from_dict(d.pop("coverage"))

        page = RuntimeDetectionListPage.from_dict(d.pop("page"))

        runtime_detection_list = cls(
            data=data,
            coverage=coverage,
            page=page,
        )

        runtime_detection_list.additional_properties = d
        return runtime_detection_list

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
