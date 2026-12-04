from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.run_package_entry_point_auto_refresh_pipeline_mode_type_0 import (
    RunPackageEntryPointAutoRefreshPipelineModeType0,
)
from ..models.run_package_entry_point_incremental_mode_type_0 import (
    RunPackageEntryPointIncrementalModeType0,
)
from ..models.run_package_entry_point_job_type_type_0 import (
    RunPackageEntryPointJobTypeType0,
)
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.dlthub_directives_dict import DlthubDirectivesDict
    from ..models.run_package_entry_point_config import RunPackageEntryPointConfig
    from ..models.t_run_args import TRunArgs
    from ..models.t_timeout_spec import TTimeoutSpec


T = TypeVar("T", bound="RunPackageEntryPoint")


@_attrs_define
class RunPackageEntryPoint:
    """
    Attributes:
        function (None | str):
        job_ref (str):
        job_type (RunPackageEntryPointJobTypeType0 | str):
        launcher (str):
        module (str):
        provider (str):
        run_id (str):
        timeout (TTimeoutSpec):
        trigger (str):
        workspace_id (str):
        allow_external_schedulers (bool | Unset):
        auto_refresh_pipeline_mode (RunPackageEntryPointAutoRefreshPipelineModeType0 | str | Unset):
        config (RunPackageEntryPointConfig | Unset):
        dashboard_sync_from_runtime (bool | Unset):
        dlthub_directives (DlthubDirectivesDict | Unset):
        incremental_mode (RunPackageEntryPointIncrementalModeType0 | str | Unset):
        intercept_signals (bool | Unset):
        interval_end (str | Unset):
        interval_start (str | Unset):
        interval_timezone (str | Unset):
        profile (str | Unset):
        refresh (bool | Unset):
        run_args (TRunArgs | Unset):
    """

    function: None | str
    job_ref: str
    job_type: RunPackageEntryPointJobTypeType0 | str
    launcher: str
    module: str
    provider: str
    run_id: str
    timeout: TTimeoutSpec
    trigger: str
    workspace_id: str
    allow_external_schedulers: bool | Unset = UNSET
    auto_refresh_pipeline_mode: (
        RunPackageEntryPointAutoRefreshPipelineModeType0 | str | Unset
    ) = UNSET
    config: RunPackageEntryPointConfig | Unset = UNSET
    dashboard_sync_from_runtime: bool | Unset = UNSET
    dlthub_directives: DlthubDirectivesDict | Unset = UNSET
    incremental_mode: RunPackageEntryPointIncrementalModeType0 | str | Unset = UNSET
    intercept_signals: bool | Unset = UNSET
    interval_end: str | Unset = UNSET
    interval_start: str | Unset = UNSET
    interval_timezone: str | Unset = UNSET
    profile: str | Unset = UNSET
    refresh: bool | Unset = UNSET
    run_args: TRunArgs | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        function: None | str
        function = self.function

        job_ref = self.job_ref

        job_type: str
        if isinstance(self.job_type, RunPackageEntryPointJobTypeType0):
            job_type = self.job_type.value
        else:
            job_type = self.job_type

        launcher = self.launcher

        module = self.module

        provider = self.provider

        run_id = self.run_id

        timeout = self.timeout.to_dict()

        trigger = self.trigger

        workspace_id = self.workspace_id

        allow_external_schedulers = self.allow_external_schedulers

        auto_refresh_pipeline_mode: str | Unset
        if isinstance(self.auto_refresh_pipeline_mode, Unset):
            auto_refresh_pipeline_mode = UNSET
        elif isinstance(
            self.auto_refresh_pipeline_mode,
            RunPackageEntryPointAutoRefreshPipelineModeType0,
        ):
            auto_refresh_pipeline_mode = self.auto_refresh_pipeline_mode.value
        else:
            auto_refresh_pipeline_mode = self.auto_refresh_pipeline_mode

        config: dict[str, Any] | Unset = UNSET
        if not isinstance(self.config, Unset):
            config = self.config.to_dict()

        dashboard_sync_from_runtime = self.dashboard_sync_from_runtime

        dlthub_directives: dict[str, Any] | Unset = UNSET
        if not isinstance(self.dlthub_directives, Unset):
            dlthub_directives = self.dlthub_directives.to_dict()

        incremental_mode: str | Unset
        if isinstance(self.incremental_mode, Unset):
            incremental_mode = UNSET
        elif isinstance(
            self.incremental_mode, RunPackageEntryPointIncrementalModeType0
        ):
            incremental_mode = self.incremental_mode.value
        else:
            incremental_mode = self.incremental_mode

        intercept_signals = self.intercept_signals

        interval_end = self.interval_end

        interval_start = self.interval_start

        interval_timezone = self.interval_timezone

        profile = self.profile

        refresh = self.refresh

        run_args: dict[str, Any] | Unset = UNSET
        if not isinstance(self.run_args, Unset):
            run_args = self.run_args.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "function": function,
                "job_ref": job_ref,
                "job_type": job_type,
                "launcher": launcher,
                "module": module,
                "provider": provider,
                "run_id": run_id,
                "timeout": timeout,
                "trigger": trigger,
                "workspace_id": workspace_id,
            }
        )
        if allow_external_schedulers is not UNSET:
            field_dict["allow_external_schedulers"] = allow_external_schedulers
        if auto_refresh_pipeline_mode is not UNSET:
            field_dict["auto_refresh_pipeline_mode"] = auto_refresh_pipeline_mode
        if config is not UNSET:
            field_dict["config"] = config
        if dashboard_sync_from_runtime is not UNSET:
            field_dict["dashboard_sync_from_runtime"] = dashboard_sync_from_runtime
        if dlthub_directives is not UNSET:
            field_dict["dlthub_directives"] = dlthub_directives
        if incremental_mode is not UNSET:
            field_dict["incremental_mode"] = incremental_mode
        if intercept_signals is not UNSET:
            field_dict["intercept_signals"] = intercept_signals
        if interval_end is not UNSET:
            field_dict["interval_end"] = interval_end
        if interval_start is not UNSET:
            field_dict["interval_start"] = interval_start
        if interval_timezone is not UNSET:
            field_dict["interval_timezone"] = interval_timezone
        if profile is not UNSET:
            field_dict["profile"] = profile
        if refresh is not UNSET:
            field_dict["refresh"] = refresh
        if run_args is not UNSET:
            field_dict["run_args"] = run_args

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.dlthub_directives_dict import (
            DlthubDirectivesDict,  # noqa: PLC0415
        )
        from ..models.run_package_entry_point_config import (
            RunPackageEntryPointConfig,  # noqa: PLC0415
        )
        from ..models.t_run_args import TRunArgs  # noqa: PLC0415
        from ..models.t_timeout_spec import TTimeoutSpec  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_function(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        function = _parse_function(d.pop("function"))

        job_ref = d.pop("job_ref")

        def _parse_job_type(data: object) -> RunPackageEntryPointJobTypeType0 | str:
            try:
                if not isinstance(data, str):
                    raise TypeError()
                job_type_type_0 = RunPackageEntryPointJobTypeType0(data)

                return job_type_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(RunPackageEntryPointJobTypeType0 | str, data)

        job_type = _parse_job_type(d.pop("job_type"))

        launcher = d.pop("launcher")

        module = d.pop("module")

        provider = d.pop("provider")

        run_id = d.pop("run_id")

        timeout = TTimeoutSpec.from_dict(d.pop("timeout"))

        trigger = d.pop("trigger")

        workspace_id = d.pop("workspace_id")

        allow_external_schedulers = d.pop("allow_external_schedulers", UNSET)

        def _parse_auto_refresh_pipeline_mode(
            data: object,
        ) -> RunPackageEntryPointAutoRefreshPipelineModeType0 | str | Unset:
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                auto_refresh_pipeline_mode_type_0 = (
                    RunPackageEntryPointAutoRefreshPipelineModeType0(data)
                )

                return auto_refresh_pipeline_mode_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                RunPackageEntryPointAutoRefreshPipelineModeType0 | str | Unset, data
            )

        auto_refresh_pipeline_mode = _parse_auto_refresh_pipeline_mode(
            d.pop("auto_refresh_pipeline_mode", UNSET)
        )

        _config = d.pop("config", UNSET)
        config: RunPackageEntryPointConfig | Unset
        if isinstance(_config, Unset):
            config = UNSET
        else:
            config = RunPackageEntryPointConfig.from_dict(_config)

        dashboard_sync_from_runtime = d.pop("dashboard_sync_from_runtime", UNSET)

        _dlthub_directives = d.pop("dlthub_directives", UNSET)
        dlthub_directives: DlthubDirectivesDict | Unset
        if isinstance(_dlthub_directives, Unset):
            dlthub_directives = UNSET
        else:
            dlthub_directives = DlthubDirectivesDict.from_dict(_dlthub_directives)

        def _parse_incremental_mode(
            data: object,
        ) -> RunPackageEntryPointIncrementalModeType0 | str | Unset:
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                incremental_mode_type_0 = RunPackageEntryPointIncrementalModeType0(data)

                return incremental_mode_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(RunPackageEntryPointIncrementalModeType0 | str | Unset, data)

        incremental_mode = _parse_incremental_mode(d.pop("incremental_mode", UNSET))

        intercept_signals = d.pop("intercept_signals", UNSET)

        interval_end = d.pop("interval_end", UNSET)

        interval_start = d.pop("interval_start", UNSET)

        interval_timezone = d.pop("interval_timezone", UNSET)

        profile = d.pop("profile", UNSET)

        refresh = d.pop("refresh", UNSET)

        _run_args = d.pop("run_args", UNSET)
        run_args: TRunArgs | Unset
        if isinstance(_run_args, Unset):
            run_args = UNSET
        else:
            run_args = TRunArgs.from_dict(_run_args)

        run_package_entry_point = cls(
            function=function,
            job_ref=job_ref,
            job_type=job_type,
            launcher=launcher,
            module=module,
            provider=provider,
            run_id=run_id,
            timeout=timeout,
            trigger=trigger,
            workspace_id=workspace_id,
            allow_external_schedulers=allow_external_schedulers,
            auto_refresh_pipeline_mode=auto_refresh_pipeline_mode,
            config=config,
            dashboard_sync_from_runtime=dashboard_sync_from_runtime,
            dlthub_directives=dlthub_directives,
            incremental_mode=incremental_mode,
            intercept_signals=intercept_signals,
            interval_end=interval_end,
            interval_start=interval_start,
            interval_timezone=interval_timezone,
            profile=profile,
            refresh=refresh,
            run_args=run_args,
        )

        run_package_entry_point.additional_properties = d
        return run_package_entry_point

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
