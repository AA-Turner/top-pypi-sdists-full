from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_history_import import AdsHistoryImport
    from ..models.ads_history_thresholds import AdsHistoryThresholds


T = TypeVar("T", bound="ListAdsHistoryImportsResponse200")


@_attrs_define
class ListAdsHistoryImportsResponse200:
    """
    Attributes:
        recommended (AdsHistoryThresholds): History-import thresholds (za-159, docs/1006 §80); the Recommended defaults
            when returned as `recommended`.
        imports (list[AdsHistoryImport]):
    """

    recommended: AdsHistoryThresholds
    imports: list[AdsHistoryImport]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        recommended = self.recommended.to_dict()

        imports = []
        for imports_item_data in self.imports:
            imports_item = imports_item_data.to_dict()
            imports.append(imports_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "recommended": recommended,
                "imports": imports,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_history_import import AdsHistoryImport  # noqa: PLC0415
        from ..models.ads_history_thresholds import AdsHistoryThresholds  # noqa: PLC0415

        d = dict(src_dict)
        recommended = AdsHistoryThresholds.from_dict(d.pop("recommended"))

        imports = []
        _imports = d.pop("imports")
        for imports_item_data in _imports:
            imports_item = AdsHistoryImport.from_dict(imports_item_data)

            imports.append(imports_item)

        list_ads_history_imports_response_200 = cls(
            recommended=recommended,
            imports=imports,
        )

        list_ads_history_imports_response_200.additional_properties = d
        return list_ads_history_imports_response_200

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
