from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.site_maker_plugin_plan import SiteMakerPluginPlan
    from ..models.site_maker_plugin_plan_envelope_catalogue_item import SiteMakerPluginPlanEnvelopeCatalogueItem


T = TypeVar("T", bound="SiteMakerPluginPlanEnvelope")


@_attrs_define
class SiteMakerPluginPlanEnvelope:
    """
    Attributes:
        plan (SiteMakerPluginPlan):
        catalogue (list[SiteMakerPluginPlanEnvelopeCatalogueItem]): The curated set the model may choose from, and
            nothing else.
    """

    plan: SiteMakerPluginPlan
    catalogue: list[SiteMakerPluginPlanEnvelopeCatalogueItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        plan = self.plan.to_dict()

        catalogue = []
        for catalogue_item_data in self.catalogue:
            catalogue_item = catalogue_item_data.to_dict()
            catalogue.append(catalogue_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "plan": plan,
                "catalogue": catalogue,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_maker_plugin_plan import SiteMakerPluginPlan  # noqa: PLC0415
        from ..models.site_maker_plugin_plan_envelope_catalogue_item import SiteMakerPluginPlanEnvelopeCatalogueItem  # noqa: PLC0415

        d = dict(src_dict)
        plan = SiteMakerPluginPlan.from_dict(d.pop("plan"))

        catalogue = []
        _catalogue = d.pop("catalogue")
        for catalogue_item_data in _catalogue:
            catalogue_item = SiteMakerPluginPlanEnvelopeCatalogueItem.from_dict(catalogue_item_data)

            catalogue.append(catalogue_item)

        site_maker_plugin_plan_envelope = cls(
            plan=plan,
            catalogue=catalogue,
        )

        site_maker_plugin_plan_envelope.additional_properties = d
        return site_maker_plugin_plan_envelope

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
