from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.footprint_site_history_results_item_scope import FootprintSiteHistoryResultsItemScope
from ..models.footprint_site_history_results_item_source import FootprintSiteHistoryResultsItemSource
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.footprint_site_history_results_item_findings_item import FootprintSiteHistoryResultsItemFindingsItem


T = TypeVar("T", bound="FootprintSiteHistoryResultsItem")


@_attrs_define
class FootprintSiteHistoryResultsItem:
    """
    Attributes:
        run_id (UUID):
        scope (FootprintSiteHistoryResultsItemScope):
        source (FootprintSiteHistoryResultsItemSource):
        sites_count (int):
        hosted (bool):
        reachable (bool):
        https (bool):
        findings (list[FootprintSiteHistoryResultsItemFindingsItem]): The check's findings that named this site.
        score (int | None | Unset): The whole check's score.
        grade (str | Unset):
        finished_at (datetime.datetime | None | Unset):
    """

    run_id: UUID
    scope: FootprintSiteHistoryResultsItemScope
    source: FootprintSiteHistoryResultsItemSource
    sites_count: int
    hosted: bool
    reachable: bool
    https: bool
    findings: list[FootprintSiteHistoryResultsItemFindingsItem]
    score: int | None | Unset = UNSET
    grade: str | Unset = UNSET
    finished_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        run_id = str(self.run_id)

        scope = self.scope.value

        source = self.source.value

        sites_count = self.sites_count

        hosted = self.hosted

        reachable = self.reachable

        https = self.https

        findings = []
        for findings_item_data in self.findings:
            findings_item = findings_item_data.to_dict()
            findings.append(findings_item)

        score: int | None | Unset
        if isinstance(self.score, Unset):
            score = UNSET
        else:
            score = self.score

        grade = self.grade

        finished_at: None | str | Unset
        if isinstance(self.finished_at, Unset):
            finished_at = UNSET
        elif isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "run_id": run_id,
                "scope": scope,
                "source": source,
                "sites_count": sites_count,
                "hosted": hosted,
                "reachable": reachable,
                "https": https,
                "findings": findings,
            }
        )
        if score is not UNSET:
            field_dict["score"] = score
        if grade is not UNSET:
            field_dict["grade"] = grade
        if finished_at is not UNSET:
            field_dict["finished_at"] = finished_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.footprint_site_history_results_item_findings_item import (
            FootprintSiteHistoryResultsItemFindingsItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        run_id = UUID(d.pop("run_id"))

        scope = FootprintSiteHistoryResultsItemScope(d.pop("scope"))

        source = FootprintSiteHistoryResultsItemSource(d.pop("source"))

        sites_count = d.pop("sites_count")

        hosted = d.pop("hosted")

        reachable = d.pop("reachable")

        https = d.pop("https")

        findings = []
        _findings = d.pop("findings")
        for findings_item_data in _findings:
            findings_item = FootprintSiteHistoryResultsItemFindingsItem.from_dict(findings_item_data)

            findings.append(findings_item)

        def _parse_score(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        score = _parse_score(d.pop("score", UNSET))

        grade = d.pop("grade", UNSET)

        def _parse_finished_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                finished_at_type_0 = datetime.datetime.fromisoformat(data)

                return finished_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        finished_at = _parse_finished_at(d.pop("finished_at", UNSET))

        footprint_site_history_results_item = cls(
            run_id=run_id,
            scope=scope,
            source=source,
            sites_count=sites_count,
            hosted=hosted,
            reachable=reachable,
            https=https,
            findings=findings,
            score=score,
            grade=grade,
            finished_at=finished_at,
        )

        footprint_site_history_results_item.additional_properties = d
        return footprint_site_history_results_item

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
