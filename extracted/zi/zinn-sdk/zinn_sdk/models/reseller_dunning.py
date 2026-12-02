from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.dunning_policy_version import DunningPolicyVersion


T = TypeVar("T", bound="ResellerDunning")


@_attrs_define
class ResellerDunning:
    """A reseller's own dunning ladder, or the platform default they fall back to.

    Attributes:
        using_platform_default (bool): True when the reseller has published no ladder of their own. `active_version`
            then carries the PLATFORM rungs their clients are chased on today, so the screen never has to render an empty
            ladder - which would describe a system in which nobody is chased at all.
        max_total_days (int): The longest a whole ladder may run. A hard coupling, not a preference: the rebill
            workflow's execution timeout is derived from it, and a longer ladder would be terminated mid-climb, leaving the
            customer neither chased nor suspended.
        active_version (DunningPolicyVersion): An immutable snapshot of one ladder's rungs.
        versions (list[DunningPolicyVersion]): Every version this reseller has published, newest first.
    """

    using_platform_default: bool
    max_total_days: int
    active_version: DunningPolicyVersion
    versions: list[DunningPolicyVersion]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        using_platform_default = self.using_platform_default

        max_total_days = self.max_total_days

        active_version = self.active_version.to_dict()

        versions = []
        for versions_item_data in self.versions:
            versions_item = versions_item_data.to_dict()
            versions.append(versions_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "using_platform_default": using_platform_default,
                "max_total_days": max_total_days,
                "active_version": active_version,
                "versions": versions,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.dunning_policy_version import DunningPolicyVersion  # noqa: PLC0415

        d = dict(src_dict)
        using_platform_default = d.pop("using_platform_default")

        max_total_days = d.pop("max_total_days")

        active_version = DunningPolicyVersion.from_dict(d.pop("active_version"))

        versions = []
        _versions = d.pop("versions")
        for versions_item_data in _versions:
            versions_item = DunningPolicyVersion.from_dict(versions_item_data)

            versions.append(versions_item)

        reseller_dunning = cls(
            using_platform_default=using_platform_default,
            max_total_days=max_total_days,
            active_version=active_version,
            versions=versions,
        )

        reseller_dunning.additional_properties = d
        return reseller_dunning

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
