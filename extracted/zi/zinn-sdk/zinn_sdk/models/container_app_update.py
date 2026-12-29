from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.container_app_update_env import ContainerAppUpdateEnv
    from ..models.container_app_update_processes_item import ContainerAppUpdateProcessesItem
    from ..models.container_app_update_runtime import ContainerAppUpdateRuntime


T = TypeVar("T", bound="ContainerAppUpdate")


@_attrs_define
class ContainerAppUpdate:
    """
    Attributes:
        name (str | Unset):
        port (int | Unset):
        health_path (str | Unset):
        custom_domains (list[str] | Unset):
        env (ContainerAppUpdateEnv | Unset):
        auto_deploy (bool | Unset): Turn push to deploy on or off. Cuts no new release.
        runtime (ContainerAppUpdateRuntime | Unset): Pick the runtime line per stack (`node`, `python`, `php`; the lines
            are `listContainerRuntimes`). An empty value or `auto` goes back to what the repository declares. A change
            rebuilds the app from its last `zinn:auto` source; an app built from its own Dockerfile keeps the version its
            `FROM` line names.
        processes (list[ContainerAppUpdateProcessesItem] | Unset): Replace the app's whole list of cron jobs and
            background workers (ZDQ-04 S3). Each runs the app's current image with its own command, gets the app's variables
            and secrets, has the plan's size, no port and no `/data` volume. A worker is a long-running process; a cron job
            runs on its schedule (UTC), one run at a time, stopped after an hour. At most 3 workers and 5 cron jobs. A paid-
            plan feature: on the free plan a non-empty list is 402 `free_no_processes`. A change cuts a new release.
        health_email (bool | Unset): Turn the weekly health e-mail for this app on or off. Cuts no new release.
        pr_previews (bool | Unset): Turn preview deploys per pull request on or off. Cuts no new release. Off also
            removes the app's open preview apps at once. Previews only run in Nuremberg: turning them on for an app in
            another location is refused with `previews_location`.
        maintenance (bool | Unset): Maintenance mode on or off (ZDQ-04 S4). Only the app's addresses move: on, they
            answer the "down for maintenance" page (503, `Retry-After: 300`, noindex) while the app keeps running; off, they
            point back at the app. Cuts no new release and restarts nothing. A stopped app keeps its paused page; a sleeping
            app is not woken by visitors.
        flood_guard (bool | Unset): Flood Guard on or off: limits how many requests one visitor can make (see
            `flood_guard_limit` on the app). Cuts no new release and restarts nothing. Another service that calls the app,
            such as a payment provider, is limited in the same way.
    """

    name: str | Unset = UNSET
    port: int | Unset = UNSET
    health_path: str | Unset = UNSET
    custom_domains: list[str] | Unset = UNSET
    env: ContainerAppUpdateEnv | Unset = UNSET
    auto_deploy: bool | Unset = UNSET
    runtime: ContainerAppUpdateRuntime | Unset = UNSET
    processes: list[ContainerAppUpdateProcessesItem] | Unset = UNSET
    health_email: bool | Unset = UNSET
    pr_previews: bool | Unset = UNSET
    maintenance: bool | Unset = UNSET
    flood_guard: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        port = self.port

        health_path = self.health_path

        custom_domains: list[str] | Unset = UNSET
        if not isinstance(self.custom_domains, Unset):
            custom_domains = self.custom_domains

        env: dict[str, Any] | Unset = UNSET
        if not isinstance(self.env, Unset):
            env = self.env.to_dict()

        auto_deploy = self.auto_deploy

        runtime: dict[str, Any] | Unset = UNSET
        if not isinstance(self.runtime, Unset):
            runtime = self.runtime.to_dict()

        processes: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.processes, Unset):
            processes = []
            for processes_item_data in self.processes:
                processes_item = processes_item_data.to_dict()
                processes.append(processes_item)

        health_email = self.health_email

        pr_previews = self.pr_previews

        maintenance = self.maintenance

        flood_guard = self.flood_guard

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if port is not UNSET:
            field_dict["port"] = port
        if health_path is not UNSET:
            field_dict["health_path"] = health_path
        if custom_domains is not UNSET:
            field_dict["custom_domains"] = custom_domains
        if env is not UNSET:
            field_dict["env"] = env
        if auto_deploy is not UNSET:
            field_dict["auto_deploy"] = auto_deploy
        if runtime is not UNSET:
            field_dict["runtime"] = runtime
        if processes is not UNSET:
            field_dict["processes"] = processes
        if health_email is not UNSET:
            field_dict["health_email"] = health_email
        if pr_previews is not UNSET:
            field_dict["pr_previews"] = pr_previews
        if maintenance is not UNSET:
            field_dict["maintenance"] = maintenance
        if flood_guard is not UNSET:
            field_dict["flood_guard"] = flood_guard

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.container_app_update_env import ContainerAppUpdateEnv  # noqa: PLC0415
        from ..models.container_app_update_processes_item import ContainerAppUpdateProcessesItem  # noqa: PLC0415
        from ..models.container_app_update_runtime import ContainerAppUpdateRuntime  # noqa: PLC0415

        d = dict(src_dict)
        name = d.pop("name", UNSET)

        port = d.pop("port", UNSET)

        health_path = d.pop("health_path", UNSET)

        custom_domains = cast(list[str], d.pop("custom_domains", UNSET))

        _env = d.pop("env", UNSET)
        env: ContainerAppUpdateEnv | Unset
        if isinstance(_env, Unset):
            env = UNSET
        else:
            env = ContainerAppUpdateEnv.from_dict(_env)

        auto_deploy = d.pop("auto_deploy", UNSET)

        _runtime = d.pop("runtime", UNSET)
        runtime: ContainerAppUpdateRuntime | Unset
        if isinstance(_runtime, Unset):
            runtime = UNSET
        else:
            runtime = ContainerAppUpdateRuntime.from_dict(_runtime)

        _processes = d.pop("processes", UNSET)
        processes: list[ContainerAppUpdateProcessesItem] | Unset = UNSET
        if _processes is not UNSET:
            processes = []
            for processes_item_data in _processes:
                processes_item = ContainerAppUpdateProcessesItem.from_dict(processes_item_data)

                processes.append(processes_item)

        health_email = d.pop("health_email", UNSET)

        pr_previews = d.pop("pr_previews", UNSET)

        maintenance = d.pop("maintenance", UNSET)

        flood_guard = d.pop("flood_guard", UNSET)

        container_app_update = cls(
            name=name,
            port=port,
            health_path=health_path,
            custom_domains=custom_domains,
            env=env,
            auto_deploy=auto_deploy,
            runtime=runtime,
            processes=processes,
            health_email=health_email,
            pr_previews=pr_previews,
            maintenance=maintenance,
            flood_guard=flood_guard,
        )

        container_app_update.additional_properties = d
        return container_app_update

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
