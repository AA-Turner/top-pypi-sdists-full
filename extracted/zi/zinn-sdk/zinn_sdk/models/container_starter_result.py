from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.container_app import ContainerApp
    from ..models.container_build import ContainerBuild


T = TypeVar("T", bound="ContainerStarterResult")


@_attrs_define
class ContainerStarterResult:
    """
    Attributes:
        app (ContainerApp):
        build (ContainerBuild):
        entries_path (str):  Example: /entries.
        entries_password (str): Shown in this answer only.
    """

    app: ContainerApp
    build: ContainerBuild
    entries_path: str
    entries_password: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        app = self.app.to_dict()

        build = self.build.to_dict()

        entries_path = self.entries_path

        entries_password = self.entries_password

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "app": app,
                "build": build,
                "entries_path": entries_path,
                "entries_password": entries_password,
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

        entries_path = d.pop("entries_path")

        entries_password = d.pop("entries_password")

        container_starter_result = cls(
            app=app,
            build=build,
            entries_path=entries_path,
            entries_password=entries_password,
        )

        container_starter_result.additional_properties = d
        return container_starter_result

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
