from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.tax_choice import TaxChoice
    from ..models.tax_registration import TaxRegistration


T = TypeVar("T", bound="TaxRegistrationList")


@_attrs_define
class TaxRegistrationList:
    """
    Attributes:
        data (list[TaxRegistration]):
        total (int):
        schemes (list[TaxChoice]): The selectable schemes, served rather than hardcoded in the console — a new scheme
            must not need a frontend release, and a stale hardcoded list is how a screen offers an option the engine
            rejects.
    """

    data: list[TaxRegistration]
    total: int
    schemes: list[TaxChoice]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        total = self.total

        schemes = []
        for schemes_item_data in self.schemes:
            schemes_item = schemes_item_data.to_dict()
            schemes.append(schemes_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "total": total,
                "schemes": schemes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.tax_choice import TaxChoice  # noqa: PLC0415
        from ..models.tax_registration import TaxRegistration  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = TaxRegistration.from_dict(data_item_data)

            data.append(data_item)

        total = d.pop("total")

        schemes = []
        _schemes = d.pop("schemes")
        for schemes_item_data in _schemes:
            schemes_item = TaxChoice.from_dict(schemes_item_data)

            schemes.append(schemes_item)

        tax_registration_list = cls(
            data=data,
            total=total,
            schemes=schemes,
        )

        tax_registration_list.additional_properties = d
        return tax_registration_list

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
