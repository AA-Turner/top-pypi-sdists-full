from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.public_footprint_check_state import PublicFootprintCheckState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.public_footprint_check_risks import PublicFootprintCheckRisks
    from ..models.public_footprint_check_sites_item import PublicFootprintCheckSitesItem


T = TypeVar("T", bound="PublicFootprintCheck")


@_attrs_define
class PublicFootprintCheck:
    """
    Attributes:
        token (str): Read the check back with this.
        state (PublicFootprintCheckState):
        sites_count (int):
        reachable_count (int):
        risks (PublicFootprintCheckRisks): How many things to look at, by how strongly each ties the sites together.
        risk_count (int):
        good_count (int): Things checked and found clear.
        sites (list[PublicFootprintCheckSitesItem]):
        started_at (datetime.datetime):
        score (int | None | Unset): 100 means nothing public ties the sites together. `null` until done.
        grade (str | Unset): A to E; empty until done.
        finished_at (datetime.datetime | None | Unset):
    """

    token: str
    state: PublicFootprintCheckState
    sites_count: int
    reachable_count: int
    risks: PublicFootprintCheckRisks
    risk_count: int
    good_count: int
    sites: list[PublicFootprintCheckSitesItem]
    started_at: datetime.datetime
    score: int | None | Unset = UNSET
    grade: str | Unset = UNSET
    finished_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        token = self.token

        state = self.state.value

        sites_count = self.sites_count

        reachable_count = self.reachable_count

        risks = self.risks.to_dict()

        risk_count = self.risk_count

        good_count = self.good_count

        sites = []
        for sites_item_data in self.sites:
            sites_item = sites_item_data.to_dict()
            sites.append(sites_item)

        started_at = self.started_at.isoformat()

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
                "token": token,
                "state": state,
                "sites_count": sites_count,
                "reachable_count": reachable_count,
                "risks": risks,
                "risk_count": risk_count,
                "good_count": good_count,
                "sites": sites,
                "started_at": started_at,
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
        from ..models.public_footprint_check_risks import PublicFootprintCheckRisks  # noqa: PLC0415
        from ..models.public_footprint_check_sites_item import PublicFootprintCheckSitesItem  # noqa: PLC0415

        d = dict(src_dict)
        token = d.pop("token")

        state = PublicFootprintCheckState(d.pop("state"))

        sites_count = d.pop("sites_count")

        reachable_count = d.pop("reachable_count")

        risks = PublicFootprintCheckRisks.from_dict(d.pop("risks"))

        risk_count = d.pop("risk_count")

        good_count = d.pop("good_count")

        sites = []
        _sites = d.pop("sites")
        for sites_item_data in _sites:
            sites_item = PublicFootprintCheckSitesItem.from_dict(sites_item_data)

            sites.append(sites_item)

        started_at = datetime.datetime.fromisoformat(d.pop("started_at"))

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

        public_footprint_check = cls(
            token=token,
            state=state,
            sites_count=sites_count,
            reachable_count=reachable_count,
            risks=risks,
            risk_count=risk_count,
            good_count=good_count,
            sites=sites,
            started_at=started_at,
            score=score,
            grade=grade,
            finished_at=finished_at,
        )

        public_footprint_check.additional_properties = d
        return public_footprint_check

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
