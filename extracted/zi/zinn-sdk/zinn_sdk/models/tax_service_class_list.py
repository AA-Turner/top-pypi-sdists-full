from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.marketplace_choice import MarketplaceChoice
    from ..models.tax_service_class_row import TaxServiceClassRow


T = TypeVar("T", bound="TaxServiceClassList")


@_attrs_define
class TaxServiceClassList:
    """
    Attributes:
        data (list[TaxServiceClassRow]):
        total (int):
        unclassified (list[str]): Sellable things with no classification. **Each of these refuses a sale the moment a
            tax registration is in force.**
        unclassified_count (int):
        inheriting (list[str]): Subjects with no row of their own that inherit the line kind's answer. **Not a gap** —
            an override nobody has needed. Reported separately so the screen can say so rather than dressing them up as work
            to do.
        inheriting_count (int):
        service_types (list[MarketplaceChoice]):
        subject_types (list[MarketplaceChoice]):
    """

    data: list[TaxServiceClassRow]
    total: int
    unclassified: list[str]
    unclassified_count: int
    inheriting: list[str]
    inheriting_count: int
    service_types: list[MarketplaceChoice]
    subject_types: list[MarketplaceChoice]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        total = self.total

        unclassified = self.unclassified

        unclassified_count = self.unclassified_count

        inheriting = self.inheriting

        inheriting_count = self.inheriting_count

        service_types = []
        for service_types_item_data in self.service_types:
            service_types_item = service_types_item_data.to_dict()
            service_types.append(service_types_item)

        subject_types = []
        for subject_types_item_data in self.subject_types:
            subject_types_item = subject_types_item_data.to_dict()
            subject_types.append(subject_types_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "total": total,
                "unclassified": unclassified,
                "unclassified_count": unclassified_count,
                "inheriting": inheriting,
                "inheriting_count": inheriting_count,
                "service_types": service_types,
                "subject_types": subject_types,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_choice import MarketplaceChoice  # noqa: PLC0415
        from ..models.tax_service_class_row import TaxServiceClassRow  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = TaxServiceClassRow.from_dict(data_item_data)

            data.append(data_item)

        total = d.pop("total")

        unclassified = cast(list[str], d.pop("unclassified"))

        unclassified_count = d.pop("unclassified_count")

        inheriting = cast(list[str], d.pop("inheriting"))

        inheriting_count = d.pop("inheriting_count")

        service_types = []
        _service_types = d.pop("service_types")
        for service_types_item_data in _service_types:
            service_types_item = MarketplaceChoice.from_dict(service_types_item_data)

            service_types.append(service_types_item)

        subject_types = []
        _subject_types = d.pop("subject_types")
        for subject_types_item_data in _subject_types:
            subject_types_item = MarketplaceChoice.from_dict(subject_types_item_data)

            subject_types.append(subject_types_item)

        tax_service_class_list = cls(
            data=data,
            total=total,
            unclassified=unclassified,
            unclassified_count=unclassified_count,
            inheriting=inheriting,
            inheriting_count=inheriting_count,
            service_types=service_types,
            subject_types=subject_types,
        )

        tax_service_class_list.additional_properties = d
        return tax_service_class_list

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
