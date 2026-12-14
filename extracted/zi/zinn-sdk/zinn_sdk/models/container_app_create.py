from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.container_app_create_plan import ContainerAppCreatePlan
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.container_app_create_env import ContainerAppCreateEnv


T = TypeVar("T", bound="ContainerAppCreate")


@_attrs_define
class ContainerAppCreate:
    """
    Attributes:
        name (str):
        plan (ContainerAppCreatePlan):
        port (int | Unset):
        health_path (str | Unset):
        volume (bool | Unset):
        custom_domains (list[str] | Unset):
        env (ContainerAppCreateEnv | Unset):
    """

    name: str
    plan: ContainerAppCreatePlan
    port: int | Unset = UNSET
    health_path: str | Unset = UNSET
    volume: bool | Unset = UNSET
    custom_domains: list[str] | Unset = UNSET
    env: ContainerAppCreateEnv | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        plan = self.plan.value

        port = self.port

        health_path = self.health_path

        volume = self.volume

        custom_domains: list[str] | Unset = UNSET
        if not isinstance(self.custom_domains, Unset):
            custom_domains = self.custom_domains

        env: dict[str, Any] | Unset = UNSET
        if not isinstance(self.env, Unset):
            env = self.env.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "plan": plan,
            }
        )
        if port is not UNSET:
            field_dict["port"] = port
        if health_path is not UNSET:
            field_dict["health_path"] = health_path
        if volume is not UNSET:
            field_dict["volume"] = volume
        if custom_domains is not UNSET:
            field_dict["custom_domains"] = custom_domains
        if env is not UNSET:
            field_dict["env"] = env

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.container_app_create_env import ContainerAppCreateEnv  # noqa: PLC0415

        d = dict(src_dict)
        name = d.pop("name")

        plan = ContainerAppCreatePlan(d.pop("plan"))

        port = d.pop("port", UNSET)

        health_path = d.pop("health_path", UNSET)

        volume = d.pop("volume", UNSET)

        custom_domains = cast(list[str], d.pop("custom_domains", UNSET))

        _env = d.pop("env", UNSET)
        env: ContainerAppCreateEnv | Unset
        if isinstance(_env, Unset):
            env = UNSET
        else:
            env = ContainerAppCreateEnv.from_dict(_env)

        container_app_create = cls(
            name=name,
            plan=plan,
            port=port,
            health_path=health_path,
            volume=volume,
            custom_domains=custom_domains,
            env=env,
        )

        container_app_create.additional_properties = d
        return container_app_create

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
