from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.container_app import ContainerApp
    from ..models.container_app_list_plans_item import ContainerAppListPlansItem
    from ..models.container_location import ContainerLocation


T = TypeVar("T", bound="ContainerAppList")


@_attrs_define
class ContainerAppList:
    """
    Attributes:
        results (list[ContainerApp]):
        open_ (bool):
        builds_open (bool): True when this organisation may build images from a git repository (`POST
            /v1/containers/{app_id}/builds`).
        needs_plan (bool): True when creating an app needs a free paid plan of its size (every customer organisation);
            buy one at checkout with `line=product_line` and `plan=<code>`.
        product_line (str): The catalogue line the plans are sold on.
        locations (list[ContainerLocation]): Where a new app can run. The first one is used when none is chosen.
        plans (list[ContainerAppListPlansItem]):
    """

    results: list[ContainerApp]
    open_: bool
    builds_open: bool
    needs_plan: bool
    product_line: str
    locations: list[ContainerLocation]
    plans: list[ContainerAppListPlansItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        results = []
        for results_item_data in self.results:
            results_item = results_item_data.to_dict()
            results.append(results_item)

        open_ = self.open_

        builds_open = self.builds_open

        needs_plan = self.needs_plan

        product_line = self.product_line

        locations = []
        for locations_item_data in self.locations:
            locations_item = locations_item_data.to_dict()
            locations.append(locations_item)

        plans = []
        for plans_item_data in self.plans:
            plans_item = plans_item_data.to_dict()
            plans.append(plans_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "results": results,
                "open": open_,
                "builds_open": builds_open,
                "needs_plan": needs_plan,
                "product_line": product_line,
                "locations": locations,
                "plans": plans,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.container_app import ContainerApp  # noqa: PLC0415
        from ..models.container_app_list_plans_item import ContainerAppListPlansItem  # noqa: PLC0415
        from ..models.container_location import ContainerLocation  # noqa: PLC0415

        d = dict(src_dict)
        results = []
        _results = d.pop("results")
        for results_item_data in _results:
            results_item = ContainerApp.from_dict(results_item_data)

            results.append(results_item)

        open_ = d.pop("open")

        builds_open = d.pop("builds_open")

        needs_plan = d.pop("needs_plan")

        product_line = d.pop("product_line")

        locations = []
        _locations = d.pop("locations")
        for locations_item_data in _locations:
            locations_item = ContainerLocation.from_dict(locations_item_data)

            locations.append(locations_item)

        plans = []
        _plans = d.pop("plans")
        for plans_item_data in _plans:
            plans_item = ContainerAppListPlansItem.from_dict(plans_item_data)

            plans.append(plans_item)

        container_app_list = cls(
            results=results,
            open_=open_,
            builds_open=builds_open,
            needs_plan=needs_plan,
            product_line=product_line,
            locations=locations,
            plans=plans,
        )

        container_app_list.additional_properties = d
        return container_app_list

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
