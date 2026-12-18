from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ManagedCarePatchRun")


@_attrs_define
class ManagedCarePatchRun:
    """
    Attributes:
        patched_at (datetime.datetime):
        package_count (int):
        packages (str): The packages that run changed, newline-separated.
    """

    patched_at: datetime.datetime
    package_count: int
    packages: str

    def to_dict(self) -> dict[str, Any]:
        patched_at = self.patched_at.isoformat()

        package_count = self.package_count

        packages = self.packages

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "patched_at": patched_at,
                "package_count": package_count,
                "packages": packages,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        patched_at = datetime.datetime.fromisoformat(d.pop("patched_at"))

        package_count = d.pop("package_count")

        packages = d.pop("packages")

        managed_care_patch_run = cls(
            patched_at=patched_at,
            package_count=package_count,
            packages=packages,
        )

        return managed_care_patch_run
