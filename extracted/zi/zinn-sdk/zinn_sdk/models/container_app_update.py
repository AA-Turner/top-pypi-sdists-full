from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.container_app_update_env import ContainerAppUpdateEnv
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
    """

    name: str | Unset = UNSET
    port: int | Unset = UNSET
    health_path: str | Unset = UNSET
    custom_domains: list[str] | Unset = UNSET
    env: ContainerAppUpdateEnv | Unset = UNSET
    auto_deploy: bool | Unset = UNSET
    runtime: ContainerAppUpdateRuntime | Unset = UNSET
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

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.container_app_update_env import ContainerAppUpdateEnv  # noqa: PLC0415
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

        container_app_update = cls(
            name=name,
            port=port,
            health_path=health_path,
            custom_domains=custom_domains,
            env=env,
            auto_deploy=auto_deploy,
            runtime=runtime,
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
