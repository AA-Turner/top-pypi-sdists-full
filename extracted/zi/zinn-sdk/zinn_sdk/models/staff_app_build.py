from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.staff_app_build_platform import StaffAppBuildPlatform

T = TypeVar("T", bound="StaffAppBuild")


@_attrs_define
class StaffAppBuild:
    """
    Attributes:
        name (str):
        platform (StaffAppBuildPlatform):
        package (str):
        version_name (str):
        version_code (int):
        size (int):
        sha256 (str):
        signed_by (str): SHA-256 of the signing certificate; empty for an unsigned build.
        published_at (datetime.datetime):
        url (str):
    """

    name: str
    platform: StaffAppBuildPlatform
    package: str
    version_name: str
    version_code: int
    size: int
    sha256: str
    signed_by: str
    published_at: datetime.datetime
    url: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        platform = self.platform.value

        package = self.package

        version_name = self.version_name

        version_code = self.version_code

        size = self.size

        sha256 = self.sha256

        signed_by = self.signed_by

        published_at = self.published_at.isoformat()

        url = self.url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "platform": platform,
                "package": package,
                "version_name": version_name,
                "version_code": version_code,
                "size": size,
                "sha256": sha256,
                "signed_by": signed_by,
                "published_at": published_at,
                "url": url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        platform = StaffAppBuildPlatform(d.pop("platform"))

        package = d.pop("package")

        version_name = d.pop("version_name")

        version_code = d.pop("version_code")

        size = d.pop("size")

        sha256 = d.pop("sha256")

        signed_by = d.pop("signed_by")

        published_at = datetime.datetime.fromisoformat(d.pop("published_at"))

        url = d.pop("url")

        staff_app_build = cls(
            name=name,
            platform=platform,
            package=package,
            version_name=version_name,
            version_code=version_code,
            size=size,
            sha256=sha256,
            signed_by=signed_by,
            published_at=published_at,
            url=url,
        )

        staff_app_build.additional_properties = d
        return staff_app_build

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
