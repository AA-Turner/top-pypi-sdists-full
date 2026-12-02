from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ai_driver_health import AiDriverHealth
    from ..models.ai_failure import AiFailure
    from ..models.ai_surface_model import AiSurfaceModel
    from ..models.ai_usage_summary import AiUsageSummary
    from ..models.ai_wiring import AiWiring


T = TypeVar("T", bound="AdminAiStatus")


@_attrs_define
class AdminAiStatus:
    """The admin console's AI-layer visibility payload.

    Attributes:
        wiring (AiWiring): How the LLM layer is configured. Contains no credentials — only whether each one is present
            (CLAUDE.md 2.4).
        drivers (list[AiDriverHealth]):
        usage (AiUsageSummary): Platform-wide LLM totals over the reporting window.
        failures (list[AiFailure]):
        surfaces (list[AiSurfaceModel]): Every registered platform AI surface and its resolved model.
    """

    wiring: AiWiring
    drivers: list[AiDriverHealth]
    usage: AiUsageSummary
    failures: list[AiFailure]
    surfaces: list[AiSurfaceModel]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        wiring = self.wiring.to_dict()

        drivers = []
        for drivers_item_data in self.drivers:
            drivers_item = drivers_item_data.to_dict()
            drivers.append(drivers_item)

        usage = self.usage.to_dict()

        failures = []
        for failures_item_data in self.failures:
            failures_item = failures_item_data.to_dict()
            failures.append(failures_item)

        surfaces = []
        for surfaces_item_data in self.surfaces:
            surfaces_item = surfaces_item_data.to_dict()
            surfaces.append(surfaces_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "wiring": wiring,
                "drivers": drivers,
                "usage": usage,
                "failures": failures,
                "surfaces": surfaces,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ai_driver_health import AiDriverHealth  # noqa: PLC0415
        from ..models.ai_failure import AiFailure  # noqa: PLC0415
        from ..models.ai_surface_model import AiSurfaceModel  # noqa: PLC0415
        from ..models.ai_usage_summary import AiUsageSummary  # noqa: PLC0415
        from ..models.ai_wiring import AiWiring  # noqa: PLC0415

        d = dict(src_dict)
        wiring = AiWiring.from_dict(d.pop("wiring"))

        drivers = []
        _drivers = d.pop("drivers")
        for drivers_item_data in _drivers:
            drivers_item = AiDriverHealth.from_dict(drivers_item_data)

            drivers.append(drivers_item)

        usage = AiUsageSummary.from_dict(d.pop("usage"))

        failures = []
        _failures = d.pop("failures")
        for failures_item_data in _failures:
            failures_item = AiFailure.from_dict(failures_item_data)

            failures.append(failures_item)

        surfaces = []
        _surfaces = d.pop("surfaces")
        for surfaces_item_data in _surfaces:
            surfaces_item = AiSurfaceModel.from_dict(surfaces_item_data)

            surfaces.append(surfaces_item)

        admin_ai_status = cls(
            wiring=wiring,
            drivers=drivers,
            usage=usage,
            failures=failures,
            surfaces=surfaces,
        )

        admin_ai_status.additional_properties = d
        return admin_ai_status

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
