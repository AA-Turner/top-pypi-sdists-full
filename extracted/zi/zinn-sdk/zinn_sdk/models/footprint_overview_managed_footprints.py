from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.footprint_overview_managed_footprints_groups import FootprintOverviewManagedFootprintsGroups


T = TypeVar("T", bound="FootprintOverviewManagedFootprints")


@_attrs_define
class FootprintOverviewManagedFootprints:
    """The footprints the Footprint-Free line manages automatically: `sold` is the `managed_footprints` entitlement the
    account's plans grant (0 when none does), `measured` is how many the platform's code measurably manages, by `groups`
    (`wordpress` stripped by Zinn® Footprint, `crawler` SEO crawler families shut out, `edge` per-site placements,
    `watched` cross-site signals the checker reads).

        Attributes:
            sold (int):
            measured (int):
            groups (FootprintOverviewManagedFootprintsGroups):
    """

    sold: int
    measured: int
    groups: FootprintOverviewManagedFootprintsGroups
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        sold = self.sold

        measured = self.measured

        groups = self.groups.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "sold": sold,
                "measured": measured,
                "groups": groups,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.footprint_overview_managed_footprints_groups import FootprintOverviewManagedFootprintsGroups  # noqa: PLC0415

        d = dict(src_dict)
        sold = d.pop("sold")

        measured = d.pop("measured")

        groups = FootprintOverviewManagedFootprintsGroups.from_dict(d.pop("groups"))

        footprint_overview_managed_footprints = cls(
            sold=sold,
            measured=measured,
            groups=groups,
        )

        footprint_overview_managed_footprints.additional_properties = d
        return footprint_overview_managed_footprints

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
