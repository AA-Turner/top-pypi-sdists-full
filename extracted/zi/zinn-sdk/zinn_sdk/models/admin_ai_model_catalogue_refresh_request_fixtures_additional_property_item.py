from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_ai_model_catalogue_refresh_request_fixtures_additional_property_item_modality import (
    AdminAiModelCatalogueRefreshRequestFixturesAdditionalPropertyItemModality,
)
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminAiModelCatalogueRefreshRequestFixturesAdditionalPropertyItem")


@_attrs_define
class AdminAiModelCatalogueRefreshRequestFixturesAdditionalPropertyItem:
    """
    Attributes:
        model_id (str):
        label (str | Unset):
        released (datetime.date | Unset):
        modality (AdminAiModelCatalogueRefreshRequestFixturesAdditionalPropertyItemModality | Unset):
        context (int | Unset):
        max_output (int | Unset):
        capabilities (list[str] | Unset):
        feed_input (str | Unset): USD per million input tokens.
        feed_output (str | Unset): USD per million output tokens.
        image_usd_micros (int | Unset):
    """

    model_id: str
    label: str | Unset = UNSET
    released: datetime.date | Unset = UNSET
    modality: AdminAiModelCatalogueRefreshRequestFixturesAdditionalPropertyItemModality | Unset = UNSET
    context: int | Unset = UNSET
    max_output: int | Unset = UNSET
    capabilities: list[str] | Unset = UNSET
    feed_input: str | Unset = UNSET
    feed_output: str | Unset = UNSET
    image_usd_micros: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        model_id = self.model_id

        label = self.label

        released: str | Unset = UNSET
        if not isinstance(self.released, Unset):
            released = self.released.isoformat()

        modality: str | Unset = UNSET
        if not isinstance(self.modality, Unset):
            modality = self.modality.value

        context = self.context

        max_output = self.max_output

        capabilities: list[str] | Unset = UNSET
        if not isinstance(self.capabilities, Unset):
            capabilities = self.capabilities

        feed_input = self.feed_input

        feed_output = self.feed_output

        image_usd_micros = self.image_usd_micros

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "model_id": model_id,
            }
        )
        if label is not UNSET:
            field_dict["label"] = label
        if released is not UNSET:
            field_dict["released"] = released
        if modality is not UNSET:
            field_dict["modality"] = modality
        if context is not UNSET:
            field_dict["context"] = context
        if max_output is not UNSET:
            field_dict["max_output"] = max_output
        if capabilities is not UNSET:
            field_dict["capabilities"] = capabilities
        if feed_input is not UNSET:
            field_dict["feed_input"] = feed_input
        if feed_output is not UNSET:
            field_dict["feed_output"] = feed_output
        if image_usd_micros is not UNSET:
            field_dict["image_usd_micros"] = image_usd_micros

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        model_id = d.pop("model_id")

        label = d.pop("label", UNSET)

        _released = d.pop("released", UNSET)
        released: datetime.date | Unset
        if isinstance(_released, Unset):
            released = UNSET
        else:
            released = datetime.date.fromisoformat(_released)

        _modality = d.pop("modality", UNSET)
        modality: AdminAiModelCatalogueRefreshRequestFixturesAdditionalPropertyItemModality | Unset
        if isinstance(_modality, Unset):
            modality = UNSET
        else:
            modality = AdminAiModelCatalogueRefreshRequestFixturesAdditionalPropertyItemModality(_modality)

        context = d.pop("context", UNSET)

        max_output = d.pop("max_output", UNSET)

        capabilities = cast(list[str], d.pop("capabilities", UNSET))

        feed_input = d.pop("feed_input", UNSET)

        feed_output = d.pop("feed_output", UNSET)

        image_usd_micros = d.pop("image_usd_micros", UNSET)

        admin_ai_model_catalogue_refresh_request_fixtures_additional_property_item = cls(
            model_id=model_id,
            label=label,
            released=released,
            modality=modality,
            context=context,
            max_output=max_output,
            capabilities=capabilities,
            feed_input=feed_input,
            feed_output=feed_output,
            image_usd_micros=image_usd_micros,
        )

        admin_ai_model_catalogue_refresh_request_fixtures_additional_property_item.additional_properties = d
        return admin_ai_model_catalogue_refresh_request_fixtures_additional_property_item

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
