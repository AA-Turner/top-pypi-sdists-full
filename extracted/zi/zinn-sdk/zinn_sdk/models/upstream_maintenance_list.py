from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.upstream_component_state import UpstreamComponentState
    from ..models.upstream_maintenance import UpstreamMaintenance
    from ..models.upstream_provider_state import UpstreamProviderState


T = TypeVar("T", bound="UpstreamMaintenanceList")


@_attrs_define
class UpstreamMaintenanceList:
    """
    Attributes:
        data (list[UpstreamMaintenance]):
        components (list[UpstreamComponentState]):
        providers (list[UpstreamProviderState]): W29-A, 2026-08-26. Every upstream supplier we depend on, by NAME, with
            the last reading for each.

            ⛔⛔ **THE STAFF PROJECTION. `vendor` is the real company and must never be rendered to a customer** (§2.6, owner
            ruling 2026-08-26: never name the hosting suppliers; the SEO data vendor is published as *"SEO Data API"*). The
            public counterpart carries `public_label`, which is EMPTY for every supplier that may not be named, and is
            served by the status-page Worker rather than by this API.

            ⭐ The list is the **registry**, not the table: a supplier we have never successfully polled appears here with
            `checked_at: null`, because absent and healthy are indistinguishable to a reader and only one of them wants a
            human (§2.44).
        unannounced (int): Open windows that map to a region we host in and have not been announced. ⭐ Reported even
            when it is `0`, so "we looked and there is nothing" is distinguishable from "the sweep never ran".
    """

    data: list[UpstreamMaintenance]
    components: list[UpstreamComponentState]
    providers: list[UpstreamProviderState]
    unannounced: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        components = []
        for components_item_data in self.components:
            components_item = components_item_data.to_dict()
            components.append(components_item)

        providers = []
        for providers_item_data in self.providers:
            providers_item = providers_item_data.to_dict()
            providers.append(providers_item)

        unannounced = self.unannounced

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "components": components,
                "providers": providers,
                "unannounced": unannounced,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.upstream_component_state import UpstreamComponentState  # noqa: PLC0415
        from ..models.upstream_maintenance import UpstreamMaintenance  # noqa: PLC0415
        from ..models.upstream_provider_state import UpstreamProviderState  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = UpstreamMaintenance.from_dict(data_item_data)

            data.append(data_item)

        components = []
        _components = d.pop("components")
        for components_item_data in _components:
            components_item = UpstreamComponentState.from_dict(components_item_data)

            components.append(components_item)

        providers = []
        _providers = d.pop("providers")
        for providers_item_data in _providers:
            providers_item = UpstreamProviderState.from_dict(providers_item_data)

            providers.append(providers_item)

        unannounced = d.pop("unannounced")

        upstream_maintenance_list = cls(
            data=data,
            components=components,
            providers=providers,
            unannounced=unannounced,
        )

        upstream_maintenance_list.additional_properties = d
        return upstream_maintenance_list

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
