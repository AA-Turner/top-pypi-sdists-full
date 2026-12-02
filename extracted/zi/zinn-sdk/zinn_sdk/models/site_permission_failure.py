from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="SitePermissionFailure")


@_attrs_define
class SitePermissionFailure:
    """One file whose permissions the vendor's check flagged.

    Attributes:
        path (str): The file, relative to the package root. ⛔ Never the vendor's absolute host path — that names our
            supplier's filesystem layout to the customer. Example: public_html/wp-config.php.
        recommended (int | None): The mode the vendor recommends, as a decimal integer. **Null** where the platform
            named a file without naming a mode — never a guessed `644`, because this number is applied to the customer's
            live file by `fixSiteFilePermissions`, which skips the nulls. Example: 644.
    """

    path: str
    recommended: int | None

    def to_dict(self) -> dict[str, Any]:
        path = self.path

        recommended: int | None
        recommended = self.recommended

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "path": path,
                "recommended": recommended,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        path = d.pop("path")

        def _parse_recommended(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        recommended = _parse_recommended(d.pop("recommended"))

        site_permission_failure = cls(
            path=path,
            recommended=recommended,
        )

        return site_permission_failure
