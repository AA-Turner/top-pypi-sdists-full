from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.package_changes_packages import PackageChangesPackages


T = TypeVar("T", bound="PackageChanges")


@_attrs_define
class PackageChanges:
    """Changes to a campaign's Pulumi providers, by package name
    (`@olyzon-tv/pulumi-…` only): the version to install, `latest` for the
    newest, or `null` to remove it. Those not named keep their version.

        Attributes:
            packages (PackageChangesPackages):
    """

    packages: PackageChangesPackages
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.package_changes_packages import PackageChangesPackages  # noqa: PLC0415

        packages = self.packages.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "packages": packages,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.package_changes_packages import PackageChangesPackages  # noqa: PLC0415

        d = dict(src_dict)
        packages = PackageChangesPackages.from_dict(d.pop("packages"))

        package_changes = cls(
            packages=packages,
        )

        package_changes.additional_properties = d
        return package_changes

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
