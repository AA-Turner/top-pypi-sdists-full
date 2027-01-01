from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from typing import cast

if TYPE_CHECKING:
  from ..models.published_release import PublishedRelease
  from ..models.release_counts import ReleaseCounts
  from ..models.release_forge import ReleaseForge





T = TypeVar("T", bound="Releases")



@_attrs_define
class Releases:
    """ 
        Attributes:
            releases (list[PublishedRelease]):
            total (int): Releases matching every filter.
            all_ (int): Releases with no filter at all.
            page (int):
            per_page (int):
            counts (ReleaseCounts):
            forges (list[ReleaseForge]): Each forge that has a repository on the list or being read.
            filling (bool): True while a repository's first read has neither finished nor
                failed, so a short list is not mistaken for a repository with no
                releases.
     """

    releases: list[PublishedRelease]
    total: int
    all_: int
    page: int
    per_page: int
    counts: ReleaseCounts
    forges: list[ReleaseForge]
    filling: bool





    def to_dict(self) -> dict[str, Any]:
        from ..models.published_release import PublishedRelease # noqa: PLC0415
        from ..models.release_counts import ReleaseCounts # noqa: PLC0415
        from ..models.release_forge import ReleaseForge # noqa: PLC0415
        releases = []
        for releases_item_data in self.releases:
            releases_item = releases_item_data.to_dict()
            releases.append(releases_item)



        total = self.total

        all_ = self.all_

        page = self.page

        per_page = self.per_page

        counts = self.counts.to_dict()

        forges = []
        for forges_item_data in self.forges:
            forges_item = forges_item_data.to_dict()
            forges.append(forges_item)



        filling = self.filling


        field_dict: dict[str, Any] = {}

        field_dict.update({
            "releases": releases,
            "total": total,
            "all": all_,
            "page": page,
            "perPage": per_page,
            "counts": counts,
            "forges": forges,
            "filling": filling,
        })

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.published_release import PublishedRelease # noqa: PLC0415
        from ..models.release_counts import ReleaseCounts # noqa: PLC0415
        from ..models.release_forge import ReleaseForge # noqa: PLC0415
        d = dict(src_dict)
        releases = []
        _releases = d.pop("releases")
        for releases_item_data in (_releases):
            releases_item = PublishedRelease.from_dict(releases_item_data)



            releases.append(releases_item)


        total = d.pop("total")

        all_ = d.pop("all")

        page = d.pop("page")

        per_page = d.pop("perPage")

        counts = ReleaseCounts.from_dict(d.pop("counts"))




        forges = []
        _forges = d.pop("forges")
        for forges_item_data in (_forges):
            forges_item = ReleaseForge.from_dict(forges_item_data)



            forges.append(forges_item)


        filling = d.pop("filling")

        releases = cls(
            releases=releases,
            total=total,
            all_=all_,
            page=page,
            per_page=per_page,
            counts=counts,
            forges=forges,
            filling=filling,
        )

        return releases

