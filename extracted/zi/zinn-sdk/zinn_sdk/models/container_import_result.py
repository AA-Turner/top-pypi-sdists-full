from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.container_app import ContainerApp
    from ..models.container_build import ContainerBuild


T = TypeVar("T", bound="ContainerImportResult")


@_attrs_define
class ContainerImportResult:
    """
    Attributes:
        app (ContainerApp):
        build (ContainerBuild):
        env_imported (int):
        env_to_set (list[str]): Variable names to set by hand (hidden by the platform, PORT, or not exportable).
        domains_imported (list[str]):
        domains_left (list[str]): Custom domains not brought over (free plan, or a name no certificate can be issued
            for).
    """

    app: ContainerApp
    build: ContainerBuild
    env_imported: int
    env_to_set: list[str]
    domains_imported: list[str]
    domains_left: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        app = self.app.to_dict()

        build = self.build.to_dict()

        env_imported = self.env_imported

        env_to_set = self.env_to_set

        domains_imported = self.domains_imported

        domains_left = self.domains_left

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "app": app,
                "build": build,
                "env_imported": env_imported,
                "env_to_set": env_to_set,
                "domains_imported": domains_imported,
                "domains_left": domains_left,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.container_app import ContainerApp  # noqa: PLC0415
        from ..models.container_build import ContainerBuild  # noqa: PLC0415

        d = dict(src_dict)
        app = ContainerApp.from_dict(d.pop("app"))

        build = ContainerBuild.from_dict(d.pop("build"))

        env_imported = d.pop("env_imported")

        env_to_set = cast(list[str], d.pop("env_to_set"))

        domains_imported = cast(list[str], d.pop("domains_imported"))

        domains_left = cast(list[str], d.pop("domains_left"))

        container_import_result = cls(
            app=app,
            build=build,
            env_imported=env_imported,
            env_to_set=env_to_set,
            domains_imported=domains_imported,
            domains_left=domains_left,
        )

        container_import_result.additional_properties = d
        return container_import_result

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
