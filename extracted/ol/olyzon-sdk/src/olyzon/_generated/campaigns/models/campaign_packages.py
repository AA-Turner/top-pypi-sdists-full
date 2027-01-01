from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.campaign_packages_status import CampaignPackagesStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.campaign_packages_packages import CampaignPackagesPackages


T = TypeVar("T", bound="CampaignPackages")


@_attrs_define
class CampaignPackages:
    """A campaign's Pulumi providers after an install. One that fails (no such
    version, GitHub not answering) changes nothing, its reasons in `log`.

        Attributes:
            status (CampaignPackagesStatus):
            packages (CampaignPackagesPackages): Every provider installed, at its exact version.
            log (str): What pnpm and Pulumi wrote.
    """

    status: CampaignPackagesStatus
    packages: CampaignPackagesPackages
    log: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.campaign_packages_packages import CampaignPackagesPackages  # noqa: PLC0415

        status = self.status.value

        packages = self.packages.to_dict()

        log = self.log

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
                "packages": packages,
                "log": log,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.campaign_packages_packages import CampaignPackagesPackages  # noqa: PLC0415

        d = dict(src_dict)
        status = CampaignPackagesStatus(d.pop("status"))

        packages = CampaignPackagesPackages.from_dict(d.pop("packages"))

        log = d.pop("log")

        campaign_packages = cls(
            status=status,
            packages=packages,
            log=log,
        )

        campaign_packages.additional_properties = d
        return campaign_packages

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
