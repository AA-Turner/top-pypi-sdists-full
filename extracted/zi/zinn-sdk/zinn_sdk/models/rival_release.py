from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.rival_release_analysis import RivalReleaseAnalysis
from ..models.rival_release_rival_tier import RivalReleaseRivalTier

if TYPE_CHECKING:
    from ..models.rival_capability import RivalCapability


T = TypeVar("T", bound="RivalRelease")


@_attrs_define
class RivalRelease:
    """
    Attributes:
        id (UUID):
        rival_id (UUID):
        rival_name (str):
        rival_tier (RivalReleaseRivalTier):
        our_products (list[str]):
        version (str):
        released_on (datetime.date | None):
        found_at (datetime.datetime):
        analysis (RivalReleaseAnalysis):
        analysis_error (str):
        summary (str):
        capabilities (list[RivalCapability]):
        gap_count (int): Open gaps: capabilities we lack that no ruling has closed.
        changelog (str): This version's changelog text
        changelog_url (str):
        emailed (bool): In a digest the mail provider accepted.
    """

    id: UUID
    rival_id: UUID
    rival_name: str
    rival_tier: RivalReleaseRivalTier
    our_products: list[str]
    version: str
    released_on: datetime.date | None
    found_at: datetime.datetime
    analysis: RivalReleaseAnalysis
    analysis_error: str
    summary: str
    capabilities: list[RivalCapability]
    gap_count: int
    changelog: str
    changelog_url: str
    emailed: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        rival_id = str(self.rival_id)

        rival_name = self.rival_name

        rival_tier = self.rival_tier.value

        our_products = self.our_products

        version = self.version

        released_on: None | str
        if isinstance(self.released_on, datetime.date):
            released_on = self.released_on.isoformat()
        else:
            released_on = self.released_on

        found_at = self.found_at.isoformat()

        analysis = self.analysis.value

        analysis_error = self.analysis_error

        summary = self.summary

        capabilities = []
        for capabilities_item_data in self.capabilities:
            capabilities_item = capabilities_item_data.to_dict()
            capabilities.append(capabilities_item)

        gap_count = self.gap_count

        changelog = self.changelog

        changelog_url = self.changelog_url

        emailed = self.emailed

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "rival_id": rival_id,
                "rival_name": rival_name,
                "rival_tier": rival_tier,
                "our_products": our_products,
                "version": version,
                "released_on": released_on,
                "found_at": found_at,
                "analysis": analysis,
                "analysis_error": analysis_error,
                "summary": summary,
                "capabilities": capabilities,
                "gap_count": gap_count,
                "changelog": changelog,
                "changelog_url": changelog_url,
                "emailed": emailed,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.rival_capability import RivalCapability  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        rival_id = UUID(d.pop("rival_id"))

        rival_name = d.pop("rival_name")

        rival_tier = RivalReleaseRivalTier(d.pop("rival_tier"))

        our_products = cast(list[str], d.pop("our_products"))

        version = d.pop("version")

        def _parse_released_on(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                released_on_type_0 = datetime.date.fromisoformat(data)

                return released_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        released_on = _parse_released_on(d.pop("released_on"))

        found_at = datetime.datetime.fromisoformat(d.pop("found_at"))

        analysis = RivalReleaseAnalysis(d.pop("analysis"))

        analysis_error = d.pop("analysis_error")

        summary = d.pop("summary")

        capabilities = []
        _capabilities = d.pop("capabilities")
        for capabilities_item_data in _capabilities:
            capabilities_item = RivalCapability.from_dict(capabilities_item_data)

            capabilities.append(capabilities_item)

        gap_count = d.pop("gap_count")

        changelog = d.pop("changelog")

        changelog_url = d.pop("changelog_url")

        emailed = d.pop("emailed")

        rival_release = cls(
            id=id,
            rival_id=rival_id,
            rival_name=rival_name,
            rival_tier=rival_tier,
            our_products=our_products,
            version=version,
            released_on=released_on,
            found_at=found_at,
            analysis=analysis,
            analysis_error=analysis_error,
            summary=summary,
            capabilities=capabilities,
            gap_count=gap_count,
            changelog=changelog,
            changelog_url=changelog_url,
            emailed=emailed,
        )

        rival_release.additional_properties = d
        return rival_release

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
