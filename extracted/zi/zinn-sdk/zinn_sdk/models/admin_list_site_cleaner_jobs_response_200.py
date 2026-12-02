from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.admin_site_cleaner_job import AdminSiteCleanerJob


T = TypeVar("T", bound="AdminListSiteCleanerJobsResponse200")


@_attrs_define
class AdminListSiteCleanerJobsResponse200:
    """
    Attributes:
        data (list[AdminSiteCleanerJob]):
    """

    data: list[AdminSiteCleanerJob]

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_site_cleaner_job import AdminSiteCleanerJob  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = AdminSiteCleanerJob.from_dict(data_item_data)

            data.append(data_item)

        admin_list_site_cleaner_jobs_response_200 = cls(
            data=data,
        )

        return admin_list_site_cleaner_jobs_response_200
