from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_build import SiteBuild
    from ..models.site_builder_trial import SiteBuilderTrial


T = TypeVar("T", bound="SiteBuildEnvelope")


@_attrs_define
class SiteBuildEnvelope:
    """
    Attributes:
        build (SiteBuild): One "describe a site and we build it" run.

            `files` is present on the **detail** and create responses and absent from the **list**, deliberately: a
            generated tree can be a hundred kilobytes, and a list of thirty drafts that inlined every one would be a
            response no client can render. `file_count` is always present so a list can still say something true.
        trial (SiteBuilderTrial | Unset): The **one-time** free allowance for the AI site builder. One grant per
            organization, for ever — not monthly, and not per site.

            `granted` is true because the credit was actually posted to the ledger, not because a flag was set: it is
            enforced by a `UNIQUE(org_id, reference)` constraint on the credit table rather than by application code, so it
            cannot drift from the balance it describes. A client may therefore treat it as the authority on whether to offer
            the trial.

            Published on the AI summary rather than on a builder-specific endpoint so an organization-level surface (the
            dashboard Overview) can decide whether to show the offer from the one call it already makes, never one call per
            site.
    """

    build: SiteBuild
    trial: SiteBuilderTrial | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        build = self.build.to_dict()

        trial: dict[str, Any] | Unset = UNSET
        if not isinstance(self.trial, Unset):
            trial = self.trial.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "build": build,
            }
        )
        if trial is not UNSET:
            field_dict["trial"] = trial

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_build import SiteBuild  # noqa: PLC0415
        from ..models.site_builder_trial import SiteBuilderTrial  # noqa: PLC0415

        d = dict(src_dict)
        build = SiteBuild.from_dict(d.pop("build"))

        _trial = d.pop("trial", UNSET)
        trial: SiteBuilderTrial | Unset
        if isinstance(_trial, Unset):
            trial = UNSET
        else:
            trial = SiteBuilderTrial.from_dict(_trial)

        site_build_envelope = cls(
            build=build,
            trial=trial,
        )

        site_build_envelope.additional_properties = d
        return site_build_envelope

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
