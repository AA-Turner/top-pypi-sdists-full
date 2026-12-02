from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.site_build import SiteBuild
    from ..models.site_builder_trial import SiteBuilderTrial


T = TypeVar("T", bound="SiteBuildList")


@_attrs_define
class SiteBuildList:
    """
    Attributes:
        builds (list[SiteBuild]):
        trial (SiteBuilderTrial): The **one-time** free allowance for the AI site builder. One grant per organization,
            for ever — not monthly, and not per site.

            `granted` is true because the credit was actually posted to the ledger, not because a flag was set: it is
            enforced by a `UNIQUE(org_id, reference)` constraint on the credit table rather than by application code, so it
            cannot drift from the balance it describes. A client may therefore treat it as the authority on whether to offer
            the trial.

            Published on the AI summary rather than on a builder-specific endpoint so an organization-level surface (the
            dashboard Overview) can decide whether to show the offer from the one call it already makes, never one call per
            site.
        balance_micros (int): The organization's AI credit balance, USD micros.
        spend_micros (int): What this organization has spent on the builder in total, USD micros.
    """

    builds: list[SiteBuild]
    trial: SiteBuilderTrial
    balance_micros: int
    spend_micros: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        builds = []
        for builds_item_data in self.builds:
            builds_item = builds_item_data.to_dict()
            builds.append(builds_item)

        trial = self.trial.to_dict()

        balance_micros = self.balance_micros

        spend_micros = self.spend_micros

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "builds": builds,
                "trial": trial,
                "balance_micros": balance_micros,
                "spend_micros": spend_micros,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_build import SiteBuild  # noqa: PLC0415
        from ..models.site_builder_trial import SiteBuilderTrial  # noqa: PLC0415

        d = dict(src_dict)
        builds = []
        _builds = d.pop("builds")
        for builds_item_data in _builds:
            builds_item = SiteBuild.from_dict(builds_item_data)

            builds.append(builds_item)

        trial = SiteBuilderTrial.from_dict(d.pop("trial"))

        balance_micros = d.pop("balance_micros")

        spend_micros = d.pop("spend_micros")

        site_build_list = cls(
            builds=builds,
            trial=trial,
            balance_micros=balance_micros,
            spend_micros=spend_micros,
        )

        site_build_list.additional_properties = d
        return site_build_list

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
