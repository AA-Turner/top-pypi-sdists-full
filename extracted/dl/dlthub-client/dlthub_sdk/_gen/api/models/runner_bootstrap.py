from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.run_package_entry_point import RunPackageEntryPoint
    from ..models.runner_bootstrap_http_section import RunnerBootstrapHttpSection


T = TypeVar("T", bound="RunnerBootstrap")


@_attrs_define
class RunnerBootstrap:
    """
    Attributes:
        run_id (str): Run identifier as string
        entry_point (None | RunPackageEntryPoint | Unset): The entry point itself, for a run whose code is already in
            its image; exactly one of this and run_package is set
        number_lines (bool | Unset): Whether the runner numbers every line it writes, for a provider whose logs are read
            off the container's output Default: False.
        run_package (None | RunnerBootstrapHttpSection | Unset): Run package URL and auth headers, for a run that
            fetches its entry point, code and configuration; exactly one of this and entry_point is set
        status (None | RunnerBootstrapHttpSection | Unset): Runner → API status-sync URL and auth headers; none when the
            runner reports nothing
        telemetry_dsn (None | str | Unset): Pre-built telemetry DSN — runner exports as ``RUNTIME__DLTHUB_DSN`` so dlt-
            core posts beacons to the right ingest URL; none when the runner sends no telemetry
        version (int | Unset): Bootstrap format version; a runner refuses one newer than it reads Default: 1.
    """

    run_id: str
    entry_point: None | RunPackageEntryPoint | Unset = UNSET
    number_lines: bool | Unset = False
    run_package: None | RunnerBootstrapHttpSection | Unset = UNSET
    status: None | RunnerBootstrapHttpSection | Unset = UNSET
    telemetry_dsn: None | str | Unset = UNSET
    version: int | Unset = 1
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.run_package_entry_point import (
            RunPackageEntryPoint,  # noqa: PLC0415
        )
        from ..models.runner_bootstrap_http_section import (
            RunnerBootstrapHttpSection,  # noqa: PLC0415
        )

        run_id = self.run_id

        entry_point: dict[str, Any] | None | Unset
        if isinstance(self.entry_point, Unset):
            entry_point = UNSET
        elif isinstance(self.entry_point, RunPackageEntryPoint):
            entry_point = self.entry_point.to_dict()
        else:
            entry_point = self.entry_point

        number_lines = self.number_lines

        run_package: dict[str, Any] | None | Unset
        if isinstance(self.run_package, Unset):
            run_package = UNSET
        elif isinstance(self.run_package, RunnerBootstrapHttpSection):
            run_package = self.run_package.to_dict()
        else:
            run_package = self.run_package

        status: dict[str, Any] | None | Unset
        if isinstance(self.status, Unset):
            status = UNSET
        elif isinstance(self.status, RunnerBootstrapHttpSection):
            status = self.status.to_dict()
        else:
            status = self.status

        telemetry_dsn: None | str | Unset
        if isinstance(self.telemetry_dsn, Unset):
            telemetry_dsn = UNSET
        else:
            telemetry_dsn = self.telemetry_dsn

        version = self.version

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "run_id": run_id,
            }
        )
        if entry_point is not UNSET:
            field_dict["entry_point"] = entry_point
        if number_lines is not UNSET:
            field_dict["number_lines"] = number_lines
        if run_package is not UNSET:
            field_dict["run_package"] = run_package
        if status is not UNSET:
            field_dict["status"] = status
        if telemetry_dsn is not UNSET:
            field_dict["telemetry_dsn"] = telemetry_dsn
        if version is not UNSET:
            field_dict["version"] = version

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.run_package_entry_point import (
            RunPackageEntryPoint,  # noqa: PLC0415
        )
        from ..models.runner_bootstrap_http_section import (
            RunnerBootstrapHttpSection,  # noqa: PLC0415
        )

        d = dict(src_dict)
        run_id = d.pop("run_id")

        def _parse_entry_point(data: object) -> None | RunPackageEntryPoint | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                entry_point_type_0 = RunPackageEntryPoint.from_dict(data)

                return entry_point_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | RunPackageEntryPoint | Unset, data)

        entry_point = _parse_entry_point(d.pop("entry_point", UNSET))

        number_lines = d.pop("number_lines", UNSET)

        def _parse_run_package(
            data: object,
        ) -> None | RunnerBootstrapHttpSection | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                run_package_type_0 = RunnerBootstrapHttpSection.from_dict(data)

                return run_package_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | RunnerBootstrapHttpSection | Unset, data)

        run_package = _parse_run_package(d.pop("run_package", UNSET))

        def _parse_status(data: object) -> None | RunnerBootstrapHttpSection | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                status_type_0 = RunnerBootstrapHttpSection.from_dict(data)

                return status_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | RunnerBootstrapHttpSection | Unset, data)

        status = _parse_status(d.pop("status", UNSET))

        def _parse_telemetry_dsn(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        telemetry_dsn = _parse_telemetry_dsn(d.pop("telemetry_dsn", UNSET))

        version = d.pop("version", UNSET)

        runner_bootstrap = cls(
            run_id=run_id,
            entry_point=entry_point,
            number_lines=number_lines,
            run_package=run_package,
            status=status,
            telemetry_dsn=telemetry_dsn,
            version=version,
        )

        runner_bootstrap.additional_properties = d
        return runner_bootstrap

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
