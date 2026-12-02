from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminAiModelPriceRefresh")


@_attrs_define
class AdminAiModelPriceRefresh:
    """
    Attributes:
        written (list[str]):
        unchanged (int):
        operator_disagreements (list[str]): Models where the vendor now publishes something different from an operator's
            figure. **The operator's figure was kept**; this is what a human must settle.
        still_unpriced (list[str]): Verified models no source could price, so they remain unofferable.
    """

    written: list[str]
    unchanged: int
    operator_disagreements: list[str]
    still_unpriced: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        written = self.written

        unchanged = self.unchanged

        operator_disagreements = self.operator_disagreements

        still_unpriced = self.still_unpriced

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "written": written,
                "unchanged": unchanged,
                "operator_disagreements": operator_disagreements,
                "still_unpriced": still_unpriced,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        written = cast(list[str], d.pop("written"))

        unchanged = d.pop("unchanged")

        operator_disagreements = cast(list[str], d.pop("operator_disagreements"))

        still_unpriced = cast(list[str], d.pop("still_unpriced"))

        admin_ai_model_price_refresh = cls(
            written=written,
            unchanged=unchanged,
            operator_disagreements=operator_disagreements,
            still_unpriced=still_unpriced,
        )

        admin_ai_model_price_refresh.additional_properties = d
        return admin_ai_model_price_refresh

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
