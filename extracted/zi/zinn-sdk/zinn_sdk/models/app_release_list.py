from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.runtime import Runtime

if TYPE_CHECKING:
    from ..models.app_release import AppRelease


T = TypeVar("T", bound="AppReleaseList")


@_attrs_define
class AppReleaseList:
    """
    Attributes:
        runtime (Runtime): The runtime the web server serves the site with. `node`, `python` and `ruby` are long-lived
            application processes the web server itself runs (docs/715); `dotnet` is one the platform supervises and the web
            server proxies to (docs/681 §6b).
        releases (list[AppRelease]):
    """

    runtime: Runtime
    releases: list[AppRelease]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        runtime = self.runtime.value

        releases = []
        for releases_item_data in self.releases:
            releases_item = releases_item_data.to_dict()
            releases.append(releases_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "runtime": runtime,
                "releases": releases,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.app_release import AppRelease  # noqa: PLC0415

        d = dict(src_dict)
        runtime = Runtime(d.pop("runtime"))

        releases = []
        _releases = d.pop("releases")
        for releases_item_data in _releases:
            releases_item = AppRelease.from_dict(releases_item_data)

            releases.append(releases_item)

        app_release_list = cls(
            runtime=runtime,
            releases=releases,
        )

        app_release_list.additional_properties = d
        return app_release_list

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
