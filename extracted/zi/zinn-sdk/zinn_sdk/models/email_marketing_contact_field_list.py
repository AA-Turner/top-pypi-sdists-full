from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.email_marketing_contact_field_job import EmailMarketingContactFieldJob
    from ..models.email_marketing_contact_field_list_data_item import EmailMarketingContactFieldListDataItem


T = TypeVar("T", bound="EmailMarketingContactFieldList")


@_attrs_define
class EmailMarketingContactFieldList:
    """
    Attributes:
        data (list[EmailMarketingContactFieldListDataItem]):
        jobs (list[EmailMarketingContactFieldJob]):
    """

    data: list[EmailMarketingContactFieldListDataItem]
    jobs: list[EmailMarketingContactFieldJob]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        jobs = []
        for jobs_item_data in self.jobs:
            jobs_item = jobs_item_data.to_dict()
            jobs.append(jobs_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "jobs": jobs,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_contact_field_job import EmailMarketingContactFieldJob  # noqa: PLC0415
        from ..models.email_marketing_contact_field_list_data_item import EmailMarketingContactFieldListDataItem  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = EmailMarketingContactFieldListDataItem.from_dict(data_item_data)

            data.append(data_item)

        jobs = []
        _jobs = d.pop("jobs")
        for jobs_item_data in _jobs:
            jobs_item = EmailMarketingContactFieldJob.from_dict(jobs_item_data)

            jobs.append(jobs_item)

        email_marketing_contact_field_list = cls(
            data=data,
            jobs=jobs,
        )

        email_marketing_contact_field_list.additional_properties = d
        return email_marketing_contact_field_list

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
