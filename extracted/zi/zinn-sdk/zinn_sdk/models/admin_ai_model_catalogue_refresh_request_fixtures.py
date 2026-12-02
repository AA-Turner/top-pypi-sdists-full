from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_ai_model_catalogue_refresh_request_fixtures_additional_property_item import (
        AdminAiModelCatalogueRefreshRequestFixturesAdditionalPropertyItem,
    )


T = TypeVar("T", bound="AdminAiModelCatalogueRefreshRequestFixtures")


@_attrs_define
class AdminAiModelCatalogueRefreshRequestFixtures:
    """Simulation only. Catalogue provider id -> model listings to inject."""

    additional_properties: dict[str, list[AdminAiModelCatalogueRefreshRequestFixturesAdditionalPropertyItem]] = (
        _attrs_field(init=False, factory=dict)
    )

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        for prop_name, prop in self.additional_properties.items():
            field_dict[prop_name] = []
            for additional_property_item_data in prop:
                additional_property_item = additional_property_item_data.to_dict()
                field_dict[prop_name].append(additional_property_item)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_ai_model_catalogue_refresh_request_fixtures_additional_property_item import (
            AdminAiModelCatalogueRefreshRequestFixturesAdditionalPropertyItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        admin_ai_model_catalogue_refresh_request_fixtures = cls()

        additional_properties = {}
        for prop_name, prop_dict in d.items():
            additional_property = []
            _additional_property = prop_dict
            for additional_property_item_data in _additional_property:
                additional_property_item = AdminAiModelCatalogueRefreshRequestFixturesAdditionalPropertyItem.from_dict(
                    additional_property_item_data
                )

                additional_property.append(additional_property_item)

            additional_properties[prop_name] = additional_property

        admin_ai_model_catalogue_refresh_request_fixtures.additional_properties = additional_properties
        return admin_ai_model_catalogue_refresh_request_fixtures

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> list[AdminAiModelCatalogueRefreshRequestFixturesAdditionalPropertyItem]:
        return self.additional_properties[key]

    def __setitem__(
        self, key: str, value: list[AdminAiModelCatalogueRefreshRequestFixturesAdditionalPropertyItem]
    ) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
