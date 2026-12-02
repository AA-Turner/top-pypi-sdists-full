from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_ai_model_catalogue_entry import AdminAiModelCatalogueEntry
    from ..models.admin_ai_model_catalogue_release import AdminAiModelCatalogueRelease
    from ..models.admin_ai_model_catalogue_run import AdminAiModelCatalogueRun
    from ..models.admin_ai_model_catalogue_schedule import AdminAiModelCatalogueSchedule


T = TypeVar("T", bound="AdminAiModelCatalogue")


@_attrs_define
class AdminAiModelCatalogue:
    """
    Attributes:
        keep_per_family (int):
        retiring_grace_days (int):
        aged_out_after_days (int):
        providers (list[str]):
        entries (list[AdminAiModelCatalogueEntry]):
        schedule (AdminAiModelCatalogueSchedule):
        last_run (AdminAiModelCatalogueRun | None | Unset):
        last_simulation (AdminAiModelCatalogueRun | None | Unset):
        served_release (AdminAiModelCatalogueRelease | None | Unset):
    """

    keep_per_family: int
    retiring_grace_days: int
    aged_out_after_days: int
    providers: list[str]
    entries: list[AdminAiModelCatalogueEntry]
    schedule: AdminAiModelCatalogueSchedule
    last_run: AdminAiModelCatalogueRun | None | Unset = UNSET
    last_simulation: AdminAiModelCatalogueRun | None | Unset = UNSET
    served_release: AdminAiModelCatalogueRelease | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.admin_ai_model_catalogue_release import AdminAiModelCatalogueRelease  # noqa: PLC0415
        from ..models.admin_ai_model_catalogue_run import AdminAiModelCatalogueRun  # noqa: PLC0415

        keep_per_family = self.keep_per_family

        retiring_grace_days = self.retiring_grace_days

        aged_out_after_days = self.aged_out_after_days

        providers = self.providers

        entries = []
        for entries_item_data in self.entries:
            entries_item = entries_item_data.to_dict()
            entries.append(entries_item)

        schedule = self.schedule.to_dict()

        last_run: dict[str, Any] | None | Unset
        if isinstance(self.last_run, Unset):
            last_run = UNSET
        elif isinstance(self.last_run, AdminAiModelCatalogueRun):
            last_run = self.last_run.to_dict()
        else:
            last_run = self.last_run

        last_simulation: dict[str, Any] | None | Unset
        if isinstance(self.last_simulation, Unset):
            last_simulation = UNSET
        elif isinstance(self.last_simulation, AdminAiModelCatalogueRun):
            last_simulation = self.last_simulation.to_dict()
        else:
            last_simulation = self.last_simulation

        served_release: dict[str, Any] | None | Unset
        if isinstance(self.served_release, Unset):
            served_release = UNSET
        elif isinstance(self.served_release, AdminAiModelCatalogueRelease):
            served_release = self.served_release.to_dict()
        else:
            served_release = self.served_release

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "keep_per_family": keep_per_family,
                "retiring_grace_days": retiring_grace_days,
                "aged_out_after_days": aged_out_after_days,
                "providers": providers,
                "entries": entries,
                "schedule": schedule,
            }
        )
        if last_run is not UNSET:
            field_dict["last_run"] = last_run
        if last_simulation is not UNSET:
            field_dict["last_simulation"] = last_simulation
        if served_release is not UNSET:
            field_dict["served_release"] = served_release

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_ai_model_catalogue_entry import AdminAiModelCatalogueEntry  # noqa: PLC0415
        from ..models.admin_ai_model_catalogue_release import AdminAiModelCatalogueRelease  # noqa: PLC0415
        from ..models.admin_ai_model_catalogue_run import AdminAiModelCatalogueRun  # noqa: PLC0415
        from ..models.admin_ai_model_catalogue_schedule import AdminAiModelCatalogueSchedule  # noqa: PLC0415

        d = dict(src_dict)
        keep_per_family = d.pop("keep_per_family")

        retiring_grace_days = d.pop("retiring_grace_days")

        aged_out_after_days = d.pop("aged_out_after_days")

        providers = cast(list[str], d.pop("providers"))

        entries = []
        _entries = d.pop("entries")
        for entries_item_data in _entries:
            entries_item = AdminAiModelCatalogueEntry.from_dict(entries_item_data)

            entries.append(entries_item)

        schedule = AdminAiModelCatalogueSchedule.from_dict(d.pop("schedule"))

        def _parse_last_run(data: object) -> AdminAiModelCatalogueRun | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                last_run_type_0 = AdminAiModelCatalogueRun.from_dict(data)

                return last_run_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdminAiModelCatalogueRun | None | Unset, data)

        last_run = _parse_last_run(d.pop("last_run", UNSET))

        def _parse_last_simulation(data: object) -> AdminAiModelCatalogueRun | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                last_simulation_type_0 = AdminAiModelCatalogueRun.from_dict(data)

                return last_simulation_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdminAiModelCatalogueRun | None | Unset, data)

        last_simulation = _parse_last_simulation(d.pop("last_simulation", UNSET))

        def _parse_served_release(data: object) -> AdminAiModelCatalogueRelease | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                served_release_type_0 = AdminAiModelCatalogueRelease.from_dict(data)

                return served_release_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdminAiModelCatalogueRelease | None | Unset, data)

        served_release = _parse_served_release(d.pop("served_release", UNSET))

        admin_ai_model_catalogue = cls(
            keep_per_family=keep_per_family,
            retiring_grace_days=retiring_grace_days,
            aged_out_after_days=aged_out_after_days,
            providers=providers,
            entries=entries,
            schedule=schedule,
            last_run=last_run,
            last_simulation=last_simulation,
            served_release=served_release,
        )

        admin_ai_model_catalogue.additional_properties = d
        return admin_ai_model_catalogue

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
