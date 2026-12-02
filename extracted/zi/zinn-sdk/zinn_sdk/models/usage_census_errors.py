from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.usage_census_errors_additional_property import UsageCensusErrorsAdditionalProperty


T = TypeVar("T", bound="UsageCensusErrors")


@_attrs_define
class UsageCensusErrors:
    """Per capability, per table, why a count could not be taken - a renamed model, a missing table mid-migration. Reported
    as text so it cannot be mistaken for a zero.

    """

    additional_properties: dict[str, UsageCensusErrorsAdditionalProperty] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        for prop_name, prop in self.additional_properties.items():
            field_dict[prop_name] = prop.to_dict()

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.usage_census_errors_additional_property import UsageCensusErrorsAdditionalProperty  # noqa: PLC0415

        d = dict(src_dict)
        usage_census_errors = cls()

        additional_properties = {}
        for prop_name, prop_dict in d.items():
            additional_property = UsageCensusErrorsAdditionalProperty.from_dict(prop_dict)

            additional_properties[prop_name] = additional_property

        usage_census_errors.additional_properties = additional_properties
        return usage_census_errors

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> UsageCensusErrorsAdditionalProperty:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: UsageCensusErrorsAdditionalProperty) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
