from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..types import UNSET, Unset
from typing import cast

if TYPE_CHECKING:
  from ..models.listed_milestone import ListedMilestone
  from ..models.milestone_counts import MilestoneCounts
  from ..models.milestone_forge import MilestoneForge





T = TypeVar("T", bound="MilestoneList")



@_attrs_define
class MilestoneList:
    """ 
        Attributes:
            milestones (list[ListedMilestone]):
            forges (list[MilestoneForge]): Each forge that has a repository on the list or being read.
            filling (bool): True while a repository's first read has neither finished nor
                failed, so a short list is not mistaken for a repository with no
                milestones.
            total (int | Unset): Milestones matching every filter. Only with a page.
            all_ (int | Unset): Milestones with no filter at all. Only with a page.
            page (int | Unset): The page given. Only with a page.
            per_page (int | Unset): Only with a page.
            counts (MilestoneCounts | Unset): How many milestones each filter choice would leave under all the other
                filters. Only with a page.
     """

    milestones: list[ListedMilestone]
    forges: list[MilestoneForge]
    filling: bool
    total: int | Unset = UNSET
    all_: int | Unset = UNSET
    page: int | Unset = UNSET
    per_page: int | Unset = UNSET
    counts: MilestoneCounts | Unset = UNSET





    def to_dict(self) -> dict[str, Any]:
        from ..models.listed_milestone import ListedMilestone # noqa: PLC0415
        from ..models.milestone_counts import MilestoneCounts # noqa: PLC0415
        from ..models.milestone_forge import MilestoneForge # noqa: PLC0415
        milestones = []
        for milestones_item_data in self.milestones:
            milestones_item = milestones_item_data.to_dict()
            milestones.append(milestones_item)



        forges = []
        for forges_item_data in self.forges:
            forges_item = forges_item_data.to_dict()
            forges.append(forges_item)



        filling = self.filling

        total = self.total

        all_ = self.all_

        page = self.page

        per_page = self.per_page

        counts: dict[str, Any] | Unset = UNSET
        if not isinstance(self.counts, Unset):
            counts = self.counts.to_dict()


        field_dict: dict[str, Any] = {}

        field_dict.update({
            "milestones": milestones,
            "forges": forges,
            "filling": filling,
        })
        if total is not UNSET:
            field_dict["total"] = total
        if all_ is not UNSET:
            field_dict["all"] = all_
        if page is not UNSET:
            field_dict["page"] = page
        if per_page is not UNSET:
            field_dict["perPage"] = per_page
        if counts is not UNSET:
            field_dict["counts"] = counts

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.listed_milestone import ListedMilestone # noqa: PLC0415
        from ..models.milestone_counts import MilestoneCounts # noqa: PLC0415
        from ..models.milestone_forge import MilestoneForge # noqa: PLC0415
        d = dict(src_dict)
        milestones = []
        _milestones = d.pop("milestones")
        for milestones_item_data in (_milestones):
            milestones_item = ListedMilestone.from_dict(milestones_item_data)



            milestones.append(milestones_item)


        forges = []
        _forges = d.pop("forges")
        for forges_item_data in (_forges):
            forges_item = MilestoneForge.from_dict(forges_item_data)



            forges.append(forges_item)


        filling = d.pop("filling")

        total = d.pop("total", UNSET)

        all_ = d.pop("all", UNSET)

        page = d.pop("page", UNSET)

        per_page = d.pop("perPage", UNSET)

        _counts = d.pop("counts", UNSET)
        counts: MilestoneCounts | Unset
        if isinstance(_counts,  Unset):
            counts = UNSET
        else:
            counts = MilestoneCounts.from_dict(_counts)




        milestone_list = cls(
            milestones=milestones,
            forges=forges,
            filling=filling,
            total=total,
            all_=all_,
            page=page,
            per_page=per_page,
            counts=counts,
        )

        return milestone_list

